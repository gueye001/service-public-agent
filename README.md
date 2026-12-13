# service-public-agent

Assistant qui répond aux questions sur les démarches administratives françaises **en citant mot pour
mot les fiches officielles de service-public.fr**, construit avec LangGraph et des modèles locaux
(Ollama).

Le modèle de langage ne rédige jamais la réponse : il comprend la question et extrait un passage de
la fiche, puis Python vérifie que ce passage existe vraiment dans la fiche. Une réponse est donc
toujours un texte officiel, avec sa source.

## D'où vient le projet : de la v1 à la v2

La v1, [service-public-resolver](https://huggingface.co/spaces/kgueye001/service-public-resolver),
est un pipeline de recherche sans étapes de décision : la question est comparée à 12 651
questions-réponses préparées à partir de 2 062 fiches (recherche par vecteurs et par mots-clés
fusionnées, puis reranker), et la réponse associée est renvoyée si un score dépasse un seuil.

Ses limites ont motivé une refonte complète, écrite à partir de zéro :
- **Elle ne sait répondre qu'aux questions proches de celles qui ont été préparées** : une fiche sans
  question préparée est introuvable (11 des 29 fiches attendues par le jeu d'évaluation de la v2 en
  sont absentes, surtout les fiches générales).
- **Un seuil de score décide de répondre ou non** : il ne distingue pas une question hors sujet
  d'une réponse simplement peu fiable.
- **Trop de règles écrites à la main** : chaque nouveau cas (question ambiguë, mot mal compris)
  demandait une règle de plus sur des mots-clés, par exemple « titre de séjour » sans statut →
  choisir entre étudiant, salarié, vie privée et familiale ou protection. Ces règles commençaient à
  interagir entre elles et devenaient difficiles à maintenir.

La v2 cherche directement dans le texte de toutes les fiches pour les particuliers, et remplace le
seuil par un **workflow LangGraph** : chaque cas (hors sujet, question vague, citation refusée,
échecs répétés) a sa propre étape et sa propre règle, explicite et testée. Le projet a aussi servi
d'apprentissage : construit étape par étape, en TDD, chaque décision mesurée et notée dans le journal.

## Règles de gestion

| # | Règle | Où elle s'applique |
|---|---|---|
| RG1 | La réponse est toujours un passage recopié d'une fiche officielle, jamais un texte rédigé par le modèle. | `selection` |
| RG2 | Une citation n'est affichée que si elle existe mot pour mot dans la fiche (la mise en page est ignorée). | `validation` |
| RG3 | Chaque réponse indique la fiche source : titre et lien. | `reponse` |
| RG4 | Une question qui ne concerne pas une démarche administrative est refusée poliment, sans recherche. | `analyse`, `reponse` |
| RG5 | Une question trop vague déclenche une demande de précision avant la recherche (une seule fois). | `clarify` |
| RG6 | Une citation refusée donne lieu à un nouvel essai, avec la raison du refus ; 2 essais au maximum. | `validation` |
| RG7 | Après 2 refus, aucune citation n'est affichée : l'utilisateur reçoit la fiche trouvée et son lien. | `escalade` |
| RG8 | Les autres fiches trouvées sont proposées, pour les situations différentes de la fiche principale. | `reponse`, `escalade` |
| RG9 | Seules les fiches destinées aux particuliers sont couvertes. | ingestion |
| RG10 | Par défaut, tout fonctionne en local et gratuitement : aucune question ne quitte la machine. | `llm.py` |

## Démonstration

```
$ uv run python -m service_public_agent.cli
Posez une question sur une démarche administrative (ligne vide pour quitter).

Question : comment renouveler mon titre de séjour étudiant

D'après la fiche « Étudiant étranger en France : visa de long séjour ou titre de séjour » de service-public.fr :

« La démarche se fait uniquement sur internet : Vous obtenez immédiatement, lors du dépôt de votre
demande de titre de séjour sur internet, une attestation dématérialisée de dépôt. […] »

Source : https://www.service-public.gouv.fr/particuliers/vosdroits/F2231

Votre situation est différente ? Consultez aussi :
- Carte de séjour pluriannuelle "talent-famille" : https://www.service-public.gouv.fr/particuliers/vosdroits/F35792
- Carte de séjour temporaire - Jeune au pair : https://www.service-public.gouv.fr/particuliers/vosdroits/F15813

Question : J'ai perdu mes papiers

Pouvez-vous préciser votre démarche ?
> carte d'identité
[…]

Question : Quel temps fera-t-il demain ?

Cette question ne concerne pas une démarche administrative.
```

## Fonctionnement

```
START → analyse ──┬── hors_sujet ───────────────────────────────────────► reponse → END
                  ├── vague ──► clarify (pause) ─┐
                  └── demarche ──────────────────┴► retrieval → selection → validation
                                                                   ↑            ├── valide ──► reponse → END
                                                                   └────────────┼── nouvel essai
                                                                                └── échec ──► escalade → END
```

| Étape | Rôle | Modèle |
|---|---|---|
| `analyse` | Classe la question : démarche, hors sujet ou vague | `qwen3:4b` |
| `clarify` | Met le graphe en pause et demande une précision (`interrupt`) | — |
| `retrieval` | Cherche les 3 fiches les plus proches dans Chroma et réunit les 3 meilleurs morceaux de chacune | `bge-m3` |
| `selection` | Extrait de la 1re fiche le passage qui répond à la question | `qwen3:8b` |
| `validation` | Vérifie que la citation existe mot pour mot dans la fiche (mise en page ignorée) ; sinon, nouvel essai avec l'erreur | — |
| `reponse` | Affiche la citation, sa source et les autres fiches trouvées | — |
| `escalade` | Après deux échecs, propose la fiche trouvée sans citation | — |

Principes :
- **Le modèle extrait, il ne rédige pas** : aucune information inventée ne peut atteindre l'utilisateur.
- **Un workflow à étapes fixes** plutôt qu'un agent libre : prévisible et testable étape par étape.
- **Tout ce qui est déterministe est fait en Python** : routage, validation, mise en forme.

## Résultats mesurés

Jeu d'évaluation de 33 questions (`evaluation/questions.json`) : 27 questions précises dont la fiche
attendue a été choisie à la main, 6 questions ambiguës.

| Version | Bonne réponse (27 questions précises) | Escalades | Temps moyen |
|---|---|---|---|
| Le modèle choisit parmi 5 fiches | 20/27 | 2 | 89 à 115 s |
| La recherche choisit la fiche, le modèle extrait seulement la citation | 22/27 | 3 | 26 s |
| Validation insensible à la mise en page, titre et texte séparés | **25/27** | **0** | 31 s |
| 3 morceaux de la fiche au lieu d'un | **25/27** | **0** | 58 s |

25/27 est le plafond actuel : les 2 échecs viennent de l'analyse (une question classée hors sujet à
tort) et de la recherche (une fiche classée 4e). Le dernier changement ne modifie pas le score mais
rend les citations plus utiles à la lecture (essai manuel), au prix d'un temps plus long.

Recherche seule, sur 300 questions tirées des données de la v1 du projet
(`evaluation/questions_v1.json`) : la bonne fiche est 1re dans 87 % des cas et parmi les 3 premières
dans 97 % des cas (0,11 s par question).

Mesures sur un ordinateur portable sans carte graphique ; le temps varie fortement d'un lancement à
l'autre.

## Installation

Prérequis : Python 3.12, [uv](https://docs.astral.sh/uv/), [Ollama](https://ollama.com/), environ
9 Go d'espace pour les modèles, 16 Go de mémoire conseillés.

```
git clone https://github.com/gueye001/service-public-agent.git
cd service-public-agent
uv sync

ollama pull qwen3:4b
ollama pull qwen3:8b
ollama pull bge-m3

cp .env.example .env
uv run --group ingestion python scripts/ingerer.py
```

L'ingestion télécharge le dataset [AgentPublic/service-public](https://huggingface.co/datasets/AgentPublic/service-public)
(fiches pour les particuliers, vecteurs `bge-m3` déjà calculés) et remplit la base Chroma locale
(`chroma_db/`).

## Utilisation

```
uv run python -m service_public_agent.cli          # poser des questions
uv run python -m pytest                            # 77 tests, sans Ollama ni base
uv run python scripts/evaluer.py                   # évaluation complète (33 questions)
uv run python scripts/evaluer_recherche.py         # recherche seule (300 questions)
uv run python scripts/evaluer_analyse.py           # analyse seule
```

Les réglages (modèles, nombre de fiches, nombre d'essais) se trouvent dans `.env`. Avec `ENV=prod`
et une clé `GROQ_API_KEY`, l'analyse et la citation passent par l'API Groq au lieu d'Ollama
(`bge-m3` reste local pour la recherche).

## Limites connues

- **Citation exacte n'est pas citation utile** : la validation vérifie qu'un passage existe dans la
  fiche, pas qu'il répond à la question. L'évaluation automatique ne mesure pas ce point.
- **3 morceaux de la fiche seulement** : une réponse située ailleurs dans la fiche n'est pas citable.
- **Pas de rattrapage d'une erreur de recherche** : si la 1re fiche est mauvaise, la réponse l'est aussi.
- **Questions ambiguës rarement détectées** (1 sur 6) : la liste « Consultez aussi » compense en
  partie.
- **Une seule clarification**, et des erreurs de recopie possibles dans les longues énumérations
  (escalade).
- **Lent sans carte graphique** : 30 à 60 s par question en moyenne.
- **Périmètre** : fiches pour les particuliers uniquement ; jeu d'évaluation de petite taille, écrit
  à la main.

## Structure

```
src/service_public_agent/
    graph.py        construction du graphe, validation, réponse, escalade
    nodes/          analyse, recherche, sélection
    cli.py          interface en ligne de commande
    config.py       réglages (.env)
    llm.py          modèles Ollama ou Groq
    ingestion.py    préparation des fiches pour Chroma
scripts/            ingestion et évaluations
evaluation/         jeux de questions
tests/              tests unitaires et du graphe (faux modèles, sans réseau)
docs/journal.md     décisions d'architecture (ADR), mesures et avancement
```

Les choix techniques et les expériences écartées (reranker, recherche par titres, modèles payants…)
sont détaillés dans [`docs/journal.md`](docs/journal.md).
