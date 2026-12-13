# Journal de développement — service-public-agent

Les décisions, mesures et leçons qui ont façonné le projet, en version courte. Le détail de chaque
étape reste dans l'historique Git (`git log`, commits au format Conventional Commits).

---

## 1. En bref

- **Objectif** : répondre aux questions administratives en citant mot pour mot une fiche officielle
  de service-public.fr, sans jamais laisser le modèle rédiger la réponse.
- **Résultat final** : 25/27 bonnes réponses citées et sourcées, 0 escalade (20/27 au départ).
- **Qualité** : 77 tests, écrits en TDD, sans réseau ni modèle (faux composants injectés).
- **Stack** : Python 3.12, uv, LangGraph, Chroma, Ollama (`qwen3:4b`, `qwen3:8b`, `bge-m3`),
  pytest, Ruff.

---

## 2. Architecture

```
START → analyse ──┬── hors_sujet ───────────────────────────────────────► reponse → END
                  ├── vague ──► clarify (pause) ─┐
                  └── demarche ──────────────────┴► retrieval → selection → validation
                                                                   ↑            ├── valide ──► reponse → END
                                                                   └────────────┼── nouvel essai
                                                                                └── échec ──► escalade → END
```

| Nœud | Rôle | Modèle |
|---|---|---|
| `analyse` | Intention : démarche, hors sujet ou vague | `qwen3:4b` |
| `clarify` | Demande une précision, graphe en pause (`interrupt`) | — |
| `retrieval` | 3 fiches les plus proches, 3 meilleurs morceaux réunis par fiche | `bge-m3` |
| `selection` | Extrait une citation de la 1re fiche | `qwen3:8b` |
| `validation` | Citation présente mot pour mot (espaces ignorés) ? Sinon nouvel essai | — |
| `reponse` | Citation, source, autres fiches | — |
| `escalade` | Après 2 refus : la fiche trouvée, sans citation | — |

Interface : `cli.py`. Les composants (analyseur, base, sélectionneur) sont injectés dans
`build_graph`, ce qui permet de tester tout le graphe avec de faux composants.

---

## 3. Décisions clés

Les numéros (ADR, *Architecture Decision Record*) renvoient aux commits et à l'historique.

### Principes
- **Workflow à étapes fixes, pas d'agent libre (ADR-001)** : chaque étape est prévisible et testable.
- **Le modèle comprend et extrait ; Python vérifie (ADR-001, 021)** : routage, validation et mise
  en forme sont déterministes.
- **Local et gratuit (ADR-003, 025)** : Ollama par défaut, Groq possible (`ENV=prod`). Les modèles
  payants ont été écartés : la qualité vient de la conception et de la mesure.
- **Sortie structurée, raisonnement désactivé (ADR-010)** : réponses à valeurs fermées (`Literal`),
  1,5 s au lieu de 14 s pour l'analyse.

### Données
- **Fiches pour les particuliers seulement (ADR-013)** : 2 897 fiches, 27 618 morceaux.
- **Vecteurs du dataset réutilisés (ADR-012, 016)** : `bge-m3` déjà calculé ; la question est
  vectorisée par le même modèle via Ollama (similarité 1,0 avec le vecteur du dataset).
- **Ingestion relançable (ADR-015)** : lecture en streaming, écriture par lots de 1 000 avec
  `upsert`, distance cosinus. La base n'est pas versionnée : le script la reconstruit.

### Recherche
- **Pas de filtre par thème (ADR-018)** : l'analyse se trompait de thème 3 fois sur 6 et le filtre
  excluait alors la bonne fiche. Décidé avant d'avoir des données, invalidé par la mesure.
- **La recherche par morceaux reste la meilleure (ADR-024)** : 1re fiche correcte 26/27, contre 18
  avec un reranker, 13 avec les titres seuls, 21 en fusionnant les deux. Les scores (0,60 à 0,79)
  classent les fiches mais ne permettent aucun seuil.
- **3 fiches candidates (ADR-027)** : même qualité qu'avec 5, temps divisé par deux.
- **3 morceaux par fiche au lieu d'un (ADR-030)** : citations plus utiles (voir leçon 2).

### Sélection et validation
- **La recherche choisit la fiche, le modèle extrait seulement la citation (ADR-021)** : le modèle
  choisissait moins bien que la 1re fiche de la recherche (20 contre 25 sur 27).
- **Validation insensible à la mise en page, titre et texte séparés (ADR-028)** : les 3 dernières
  escalades venaient de retours à la ligne remplacés par des espaces et du titre recopié avec le
  texte. Un mot changé reste refusé.
- **Une escalade propose la fiche trouvée (ADR-031)** : le message « aucune fiche trouvée » était
  faux quand seule la recopie avait échoué.

### Questions ambiguës
- **L'analyse seule ne les détecte pas (ADR-022)** : 1/6. Des exemples ajoutés au prompt n'ont rien
  amélioré et ont créé 3 clarifications inutiles (le modèle copiait des mots des exemples).
- **Les autres fiches sont proposées sous la réponse (ADR-023)** : compense en partie (bonne
  couverture pour 3 questions ambiguës sur 6).

### Évaluation
- **Jeu de référence** : 33 questions (27 précises, fiche attendue choisie à la main ; 6 ambiguës),
  `scripts/evaluer.py`.
- **Banc de recherche (ADR-026)** : 300 questions tirées de la v1, `scripts/evaluer_recherche.py`.
- **Chronométrage de chaque étape (ADR-019)** : champ `timings` rempli automatiquement.

---

## 4. Résultats

| Version | Bonne réponse (27) | Escalades | Temps moyen |
|---|---|---|---|
| Le modèle choisit parmi 5 fiches | 20 | 2 | 89 à 115 s |
| 3 fiches, le modèle choisit | 20 | 2 | 42 s |
| La recherche choisit, le modèle extrait (ADR-021) | 22 | 3 | 26 s |
| Espaces ignorés, titre séparé (ADR-028) | **25** | **0** | 31 s |
| 3 morceaux par fiche (ADR-030) | **25** | **0** | 58 s |

Les 2 échecs restants viennent de l'analyse (voisins bruyants classés hors sujet) et de la recherche
(prime d'activité classée 4e). Banc de 300 questions : bonne fiche 1re dans 87 % des cas, dans les
3 premières dans 97 %.

Pistes mesurées et écartées : filtre par thème, reranker `bge-reranker-v2-m3`, recherche par titres,
fusion RRF, exemples d'ambiguïté dans le prompt, modèles payants.

---

## 5. Leçons

1. **Mesurer avant de décider.** Le filtre par thème semblait logique ; la mesure l'a invalidé.
2. **Une métrique ne mesure que ce qu'on lui demande.** L'évaluation affichait 25/27, mais un essai
   réel a montré des citations exactes et inutiles (une pénalité de retard au lieu de la démarche).
3. **Diagnostiquer chaque échec un par un.** Les dernières escalades ne venaient ni du modèle ni de
   la recherche, mais d'une comparaison trop stricte et d'un message ambigu.
4. **Ne pas confier au modèle ce que le code fait mieux.** Choisir la fiche était moins fiable que
   prendre la 1re de la recherche.
5. **Des exemples dans un prompt peuvent être copiés au lieu d'être compris.**
6. **Les règles écrites à la main ne passent pas à l'échelle** (leçon de la v1).

---

## 6. Limites connues

- **Une citation exacte n'est pas forcément utile** : la pertinence n'est jugée qu'à la main.
- **Une erreur de la recherche n'est plus rattrapable** : si la 1re fiche est mauvaise, la réponse
  l'est aussi.
- **3 morceaux par fiche** : une réponse située ailleurs dans la fiche n'est pas citable.
- **Questions ambiguës** : 1/6 détectée ; une seule clarification possible.
- **Erreurs de recopie** dans les longues énumérations (un élément sauté → escalade).
- **Citation vide acceptée** par la validation ; `selection` suppose au moins une fiche.
- **Lenteur sans carte graphique** : 30 à 60 s par question, très variable d'un lancement à l'autre ;
  démarrage à froid d'environ 15 s.
- **Chronométrage** : une étape traversée deux fois ne garde que sa dernière durée.
- **Périmètre** : particuliers uniquement ; jeu d'évaluation petit et écrit à la main.

Pièges techniques rencontrés :
- Windows peut bloquer `pytest.exe` : lancer les outils avec `uv run python -m pytest`.
- Ollama plante si on lui envoie des milliers de textes d'un coup : envoyer par lots (64).
