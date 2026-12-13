# Journal de développement — service-public-agent

Assistant administratif construit avec LangGraph : il répond aux questions sur les démarches
administratives françaises à partir des fiches officielles de service-public.fr.
Refonte de la v1 `service-public-resolver` (pipeline déterministe, Space Hugging Face).

Ce journal suit le projet étape par étape : décisions, mesures, limites connues et prochaines étapes.

---

## 1. Architecture

### Principe
- Le LLM **comprend et décide**, il ne **rédige jamais** la réponse : la réponse est toujours le
  texte d'une fiche officielle.
- Un **workflow LangGraph à nœuds fixes**, plutôt qu'un agent libre : prévisible et testable nœud par nœud.
- Tout ce qui est déterministe (validation, routage) est fait en Python, sans LLM.

### Le graphe

```
START → analyse ──┬── hors_sujet ────────────────────────────────────► reponse → END
                  ├── vague ──► clarify (pause) ─┐
                  └── demarche ──────────────────┴► retrieval → selection → validation
                                                                   ↑            ├── valide ──► reponse
                                                                   └────────────┼── essais < max
                                                                                └── échec ──► escalade → END
```

| Nœud | Rôle | LLM |
|---|---|---|
| `analyse` | Intention (`demarche` / `hors_sujet` / `vague`) et thème | `qwen3:4b` |
| `clarify` | Demande une précision et met le graphe en pause (`interrupt`) | non |
| `retrieval` | 3 fiches candidates depuis Chroma, 3 meilleurs morceaux réunis par fiche | `bge-m3` (vecteur de la question) |
| `selection` | Extrait une citation de la 1re fiche | `qwen3:8b` |
| `validation` | Vérifie la citation mot pour mot (espaces ignorés) | non |
| `reponse` | Citation, source et autres fiches, ou refus poli | non |
| `escalade` | Après échecs répétés, propose la fiche trouvée sans citation | non |

Interface : `cli.py` (`uv run python -m service_public_agent.cli`).

### Le state (`state.py`)
`question`, `question_recherche`, `intention`, `theme` (liste fermée `Theme`), `question_clarification`,
`precision_utilisateur`, `candidats` (liste de `FicheCandidate` : id, titre, texte, url, score),
`fiche_choisie_id`, `citation`, `est_valide`, `erreur_validation`, `nb_tentatives`, `statut`,
`reponse`, `timings` (reducer `operator.or_`).

---

## 2. Décisions d'architecture (ADR)

**ADR-001 — Périmètre du MVP.** Workflow LangGraph à nœuds fixes. Extraction de PDF hors périmètre.
La réponse est toujours un texte officiel.

**ADR-002 — Nouveau dépôt.** Dépôt GitHub dédié ; le Space v1 reste en ligne comme référence.

**ADR-003 — Fournisseur LLM.** `ENV=dev` → Ollama local (`qwen3:4b` pour l'analyse, `qwen3:8b`
pour la sélection) ; `ENV=prod` → Groq. Pas de GPU NVIDIA, 32 Go de RAM.

**ADR-004 — Stack.** Python 3.12 (au lieu de 3.11 : uv a fixé `requires-python >=3.12`), uv +
`pyproject.toml`, LangGraph, langchain-core, Pydantic, pytest, Ruff, Space Hugging Face (Docker).

**ADR-005 — Recherche.** Vector store LangChain + Chroma, embeddings BGE-M3, filtre par thème.
La comparaison avec la v1 est reportée. *Filtre par thème abandonné : voir l'ADR-018.*

**ADR-006 — Environnement.** VS Code en local, terminal PowerShell.

**ADR-007 — Latence.** Métrique de premier plan : durée de chaque nœud (`timings`), p50/p95,
à froid et à chaud.

**ADR-008 — Clarifications multiples.** Une seule clarification pour le MVP. Avec le vrai
`analyse_node`, ajouter un cycle `clarify → analyse` limité par `MAX_CLARIFICATIONS`.

**ADR-009 — Raisonnement de Qwen3.** `reasoning=False` et `/no_think` ne désactivent pas la
réflexion de Qwen3 (problème connu). Décision : `reasoning=True`, LangChain sépare le raisonnement
(`additional_kwargs["reasoning_content"]`) de la réponse (`.content`). `MAX_TOKENS = 1024`.
Comparaison avec un découpage après `</think>` : même latence, solution officielle retenue.
*Remplacée par l'ADR-010.*

**ADR-010 — Sortie structurée et raisonnement désactivé.** Avec une sortie structurée sans champ de
texte libre, `reasoning=False` fonctionne : le format imposé ne laisse pas de place au raisonnement.
Décision : `reasoning=False` dans la fabrique ; les nœuds LLM utilisent une sortie structurée avec des
valeurs fermées (`Literal`), un prompt système et des exemples (few-shot). Thèmes en liste fermée,
provisoire, à aligner sur les catégories du dataset.

**ADR-011 — Injection de dépendance pour les nœuds LLM.** Le nœud reçoit son « analyseur » en
paramètre (`functools.partial` dans `build_graph`). En production, `build_graph()` crée le vrai ;
dans les tests, une fixture (`tests/conftest.py`) fournit un faux analyseur à règles par mots-clés.
Les règles factices quittent le code de production.

**ADR-012 — Réutiliser les embeddings du dataset.** Le dataset `AgentPublic/service-public` fournit
déjà les vecteurs BGE-M3 (colonne `embeddings_bge-m3`, 1024 dimensions, texte JSON à convertir avec
`json.loads`). On les réutilise au lieu de les recalculer sur le processeur. Condition : la question
est vectorisée avec le même modèle (BGE-M3), sinon les vecteurs ne sont pas comparables.

**ADR-013 — Périmètre Particuliers et correspondance des thèmes.** On garde les fiches dont
`audience` contient « Particuliers » (2 897 fiches sur 3 565), y compris celles qui visent aussi les
Professionnels. Une fiche peut avoir plusieurs thèmes. Correspondance avec `Theme` :

| Thème officiel | `Theme` |
|---|---|
| Papiers - Citoyenneté - Élections | `papiers` |
| Famille - Scolarité | `famille` |
| Social - Santé | `social_sante` |
| Travail - Formation | `travail` |
| Logement | `logement` |
| Transports - Mobilité | `transports` |
| Argent - Impôts - Consommation | `argent_impots` |
| Justice | `justice` |
| Étranger - Europe | `etranger` |
| Loisirs - Sports - Culture | `loisirs` (ajouté) |
| Associations, fondations et fonds de dotation | `associations` (ajouté) |

Les autres thèmes (entreprise, « Étapes de vie ») sont ignorés ; une fiche sans thème connu va dans
`autre`. Piège : « Associations, fondations et fonds de dotation » contient une virgule, alors que la
colonne `theme` sépare les thèmes par des virgules.

**ADR-014 — Format des entrées Chroma.** Une entrée par morceau du dataset :
- `id` = `chunk_id` (ex. `F1_1`) ;
- `document` = `text`, le texte officiel seul, car `validation_node` y cherche la citation mot pour
  mot ; le vecteur reste celui de `chunk_text` (titre, contexte, introduction et texte), plus riche
  pour la recherche ;
- `embedding` = `embeddings_bge-m3` converti avec `json.loads` ;
- `metadata` = `doc_id`, `titre`, `url` et un booléen par thème (`theme_logement: True`), car Chroma
  n'accepte de façon fiable que des valeurs simples ; filtre : `{"theme_logement": True}`.
Logique dans des fonctions pures testées (`est_pour_particuliers`, `convertir_themes`,
`preparer_ligne`) ; le futur script d'ingestion ne fait que les assembler.

**ADR-015 — Remplissage de Chroma.** Collection `fiches` (constante `NOM_COLLECTION`, partagée par
l'ingestion et le futur `retrieval_node`), distance **cosinus** choisie à la création (BGE-M3 est
évalué en cosinus ; score = 1 − distance, de 0 à 1, base du futur `SEUIL_SCORE`). Écriture par lots
de 1 000 (`itertools.batched` ; limite Chroma : 5 461 par appel) avec `upsert` pour que l'ingestion
soit relançable sans doublons. Lecture du dataset en streaming par un générateur : une ligne et un
lot en mémoire à la fois. `chromadb` et `langchain-chroma` sont des dépendances normales
(`retrieval_node` lit Chroma) ; `datasets` reste dans le groupe `ingestion`. Script :
`uv run --group ingestion python scripts/ingerer.py`. La base (`chroma_db/`) n'est pas versionnée :
on publie le script qui la reconstruit.

**ADR-016 — Vectoriser la question avec Ollama en développement.** Ollama propose `bge-m3`.
Expérience : le `chunk_text` de `F1_1` vectorisé par Ollama a une similarité cosinus de 1,0 avec le
vecteur du dataset (1024 dimensions des deux côtés) ; une question est vectorisée en 0,06 s à chaud
(7,6 s à froid, chargement du modèle). Décision : `embedding_model = "bge-m3"` via Ollama en
développement, à travers une fabrique `get_embeddings()` (comme `get_llm`). La solution de
production (Ollama dans l'image Docker ou `sentence-transformers`) sera choisie au déploiement.

**ADR-017 — Conception de `retrieval_node`.** Le nœud reçoit un `VectorStore` LangChain injecté
(comme l'analyseur, ADR-011) : un faux objet dans les tests, `Chroma` en production. Il cherche
`question_recherche` (qui contient la précision après une clarification), avec le filtre de
`construire_filtre` (aucun filtre pour `autre` ou un thème absent, sinon `theme_xxx: True`). Il
demande `top_k × MORCEAUX_PAR_FICHE` morceaux (5 × 4 = 20), car plusieurs morceaux viennent souvent
de la même fiche, puis `regrouper_par_fiche` garde le meilleur morceau de chaque `doc_id`, au plus
`top_k` fiches, avec score = 1 − distance. Le texte d'un candidat est ce meilleur morceau.
*Filtre de thème et valeur de `MORCEAUX_PAR_FICHE` remplacés par l'ADR-018.*

**ADR-018 — Recherche sans filtre de thème, 50 morceaux.** Expérience sur 6 questions, une variable à
la fois : A (filtre, k = 20), B (sans filtre, k = 20), C (sans filtre, k = 50). Le filtre ne gagne
jamais (2 égalités, 4 défaites) : l'analyse se trompe de thème sur 3 questions sur 6 (carte grise →
`papiers`, loyer → `associations`, licenciement → `social_sante`) et le filtre exclut alors la bonne
fiche, que la recherche sans filtre trouve en tête. Passer de k = 20 à k = 50 ne change pas les
3 premières fiches mais garantit 5 fiches (passeport : 2 → 5, naissance : 3 → 5), pour un coût
négligeable (0,07 à 0,11 s). Décision : plus de filtre (`construire_filtre` et ses tests supprimés,
visibles dans l'historique Git au commit `35698f9`) ; `MORCEAUX_PAR_FICHE = 10`. Les métadonnées
`theme_xxx` restent dans Chroma et le champ `theme` dans l'état, pour un usage futur sans exclusion
(par exemple un reclassement). Leçon : le filtre avait été décidé avant d'avoir des données
(ADR-005) ; la mesure l'a invalidé.

**ADR-019 — Chronométrage des nœuds.** Une fonction `chronometrer(nom, noeud)` (module `chrono.py`)
enveloppe chaque nœud dans `build_graph` et ajoute `{"timings": {nom: durée}}` à son résultat ; le
réducteur `operator.or_` du champ `timings` fusionne les durées. Les nœuds eux-mêmes ne changent pas,
et tout nouveau nœud ajouté au dictionnaire `noeuds` est chronométré automatiquement. Une étape
traversée deux fois (boucle sélection-validation) garde la durée de son dernier passage.

**ADR-020 — Vrai `selection_node`.** `qwen3:8b` en sortie structurée (`SelectionFiche` : `fiche_id`,
`citation`), sélectionneur injecté (comme l'analyseur, ADR-011). `construire_messages` envoie les
règles (recopier mot pour mot, ne jamais reformuler), la question et les fiches au format
`[id] titre` puis texte ; après un refus de la validation, le message d'erreur est ajouté pour que
le modèle se corrige. `fiche_id` reste un `str` (les identifiants changent à chaque question) : la
validation vérifie qu'il fait partie des candidats. Les règles factices de sélection quittent
`graph.py` pour `SelectionneurParMotsCles` dans `conftest.py` ; une fixture `composants` regroupe
les trois faux composants (`build_graph(**composants)`).
*Choix de la fiche par le modèle remplacé par l'ADR-021.*

**ADR-021 — La fiche est la 1re de la recherche ; le modèle extrait seulement la citation.**
*Implémenté (`7193e31`) : sélection 20 → 22/27, puis 25/27 avec l'ADR-028.* Jeu d'évaluation de 28 questions (`evaluation/questions.json`) : le modèle
choisit la bonne fiche 22 fois sur 27, la 1re fiche de la recherche est la bonne 25 fois sur 27.
Prendre la 1re fiche corrige 3 erreurs (passeport, carte grise, chômage après démission) et n'en crée
aucune. Le modèle ne reçoit plus qu'une fiche et renvoie seulement la citation, avec la consigne de
recopier un passage continu sans sauter de phrase. Validation et boucle de nouvelle tentative
inchangées. Contrepartie : une erreur de la recherche en tête n'est plus rattrapable (1 cas sur 27,
où le modèle se trompait aussi).

**ADR-022 — Questions ambiguës : l'analyse seule ne suffit pas.** Jeu d'évaluation porté à
33 questions (6 ambiguës) et script rapide `scripts/evaluer_analyse.py` (analyse seule). Référence :
1/6 questions ambiguës reconnues, 0 clarification inutile. Option A (inspirée de CLAM, Kuhn et al.
2023 : définition de « vague » et exemples par paires dans le prompt, aucun exemple tiré du jeu
d'évaluation) : toujours 1/6, et 3 clarifications inutiles (« permis de conduire perdu » et « aides
pour payer mon loyer » rapprochés des exemples « permis » et « aides pour »). Le modèle copie des
mots des exemples au lieu d'appliquer la règle, et ne peut pas savoir qu'une démarche a plusieurs
variantes sans voir les fiches. Décision : prompt d'origine conservé ; la détection se fera après la
recherche, à partir des titres des fiches (option B, facettes tirées des documents). Autre option
notée : répondre pour chaque situation sans demander (Tree of Clarifications, Kim et al. 2023).

**ADR-023 — Afficher les autres fiches sous la réponse.** Sous la réponse principale, une liste
« Votre situation est différente ? Consultez aussi : » donne le titre et le lien des autres fiches
candidates. Aucun nœud ni appel au modèle en plus. Sur les 6 questions ambiguës, les situations
attendues apparaissent bien pour 3 (visa, amende, congé), partiellement pour 2 (titre de séjour,
aides pour enfants), mal pour 1 (carte de séjour). Avec 10 fiches au lieu de 5, les situations
manquantes apparaissent entre la 6e et la 9e place, mais du bruit aussi (drogues, péage) :
`TOP_K = 8` retenu, à appliquer après l'ADR-021. *Remplacé par l'ADR-027 (`TOP_K = 3`).*

**ADR-024 — La recherche par morceaux reste la méthode de choix.** Mesures (1re fiche correcte sur
les 27 questions précises) : morceaux 26 ; reranker `bge-reranker-v2-m3` (question contre titre et
morceau) 18, il préfère les cas particuliers (passeport → mineur, RSA → parent isolé) ; titres seuls
13, la tournure de la question pèse autant que le sujet ; fusion RRF morceaux et titres 21. Les
scores de similarité sont serrés (0,60 à 0,79) : ni seuil absolu ni écart avec la 1re fiche ne
sépare le pertinent du hors sujet ou ne détecte l'ambiguïté. La v1 (`service-public-resolver`)
cherchait parmi 12 651 questions-réponses (une par section de fiche, 2 062 fiches) et utilisait un
reranker question contre question (`mmarco-mMiniLMv2`) surtout pour décider de répondre (seuil
−3,544) : ses idées ne se transposent pas à une recherche de fiches. La colonne `related_questions`
du dataset contient des titres d'autres fiches, pas des questions d'usagers.

**ADR-025 — Rester sur des modèles locaux et gratuits.** Un modèle payant (OpenAI) ou un quota
gratuit limité (Groq 70B : 100 000 tokens par jour, insuffisant avec 5 fiches par question) n'est
pas retenu pour l'instant : coût nul, questions qui restent sur la machine, aucune dépendance à une
clé ou à un tarif. La qualité s'améliore par la conception et la mesure. Groq reste une option
gratuite après l'ADR-021, qui divise par 5 le texte envoyé.

**ADR-026 — Banc d'essai de la recherche (300 questions de la v1).** 300 questions tirées au hasard
(`random_state=42`) parmi les 10 485 questions de la v1 dont la fiche est dans la base, figées dans
`evaluation/questions_v1.json` ; `scripts/evaluer_recherche.py` mesure le rang de la bonne fiche
(8 fiches, `MORCEAUX_PAR_FICHE` du projet). Questions issues des titres de sections : plus variées
que le jeu de référence, mais pas écrites par des usagers ; mesure stricte (une autre fiche
pertinente compte comme un échec).

**ADR-027 — 3 fiches candidates au lieu de 5 (ni 8).** Mesuré avec le modèle qui choisit encore la
fiche : sélection identique (20/27), erreurs simplement déplacées, temps moyen 89-115 s → 41,9 s.
Avec l'ADR-021, les 3 fiches servent seulement à la liste « Consultez aussi » : courte et
pertinente. Banc v1 : la bonne fiche est dans les 3 premières 292 fois sur 300. Contrepartie : une
fiche du jeu de référence sort des candidates (prime d'activité, 4e ou 5e), et les situations
voisines des questions ambiguës, souvent entre la 6e et la 9e place, ne sont plus proposées.

**ADR-028 — Comparer les citations sans tenir compte des espaces ; étiqueter le titre et le texte.**
Diagnostic des 3 escalades restantes (brouillon affichant le morceau envoyé, les citations et le
plus long passage commun) : aucune invention. Loyer et chômage : le modèle recopie le titre avant le
texte (titre et texte envoyés sans séparation). Licenciement : retours à la ligne remplacés par des
espaces (passage commun arrêté au premier retour à la ligne, 47/226 caractères). Corrections : la
validation compare `" ".join(texte.split())` des deux côtés (mêmes mots dans le même ordre, mise en
page ignorée ; un mot changé reste refusé, test garde-fou) ; le message envoyé distingue « Titre de
la fiche : » et « Texte de la fiche : ». Résultat : sélection 25/27 (plafond fixé par la recherche),
0 escalade.

**ADR-029 — Interface en ligne de commande.** `repondre(graph, question, demander)` invoque le graphe
avec un `thread_id` unique par question (`uuid4`), gère la pause de clarification (`__interrupt__`,
puis `Command(resume=...)`) et renvoie le texte ; `demander` est `input` dans le programme, une
fausse saisie dans les tests. `main()` construit le graphe une fois et boucle jusqu'à une ligne vide.
Lancement par `python -m` (les exécutables générés peuvent être bloqués par Windows).

**ADR-030 — Réunir les 3 meilleurs morceaux de chaque fiche.** Un essai réel de la CLI montre des
citations exactes mais peu utiles : le modèle ne recevait que le morceau le plus proche de la
question (titre de séjour étudiant → pénalité de 180 € en cas de retard ; passeport → envoi par
courrier depuis un consulat). L'évaluation ne le voyait pas : elle vérifie la fiche et l'existence de
la citation, pas sa pertinence. `regrouper_par_fiche` réunit désormais jusqu'à
`MORCEAUX_GARDES_PAR_FICHE = 3` morceaux par fiche, dans l'ordre de proximité, et parcourt tous les
résultats (un morceau d'une fiche retenue peut être classé après une fiche non retenue). Résultat :
titre de séjour → description de la démarche en ligne ; passeport → introduction de la fiche
(mieux, sans les étapes). Évaluation : 25/27, 0 escalade, temps moyen 31 → 58 s (texte 3 fois plus
long, et dérive de la machine pendant l'évaluation).

**ADR-031 — Une escalade propose la fiche trouvée.** Diagnostic d'une escalade (« perdu mes papiers »
→ « carte d'identité ») : bonne fiche (F31421), mais le modèle saute « carte Vitale » dans une
énumération, deux fois ; la validation refuse à juste titre. Le message « Je n'ai pas trouvé de
fiche » était faux : l'escalade affiche maintenant la 1re fiche (titre et lien) et les autres, et
garde l'ancien message seulement sans fiche. Statut inchangé (`escalade`). `lister_fiches` est
partagé avec `reponse_node`. Piste non retenue : indiquer au modèle où sa citation diverge.

---

## 3. Mesures

| Date | Mesure | Résultat |
|---|---|---|
| 2026-12-08 | `qwen3:4b`, question simple, à froid (`reasoning=True`) | 15,6 s |
| 2026-12-08 | `qwen3:4b`, question simple, à chaud (`reasoning=True`) | 13,7 s (≈ 850 caractères de raisonnement) |
| 2026-12-08 | `qwen3:4b`, question simple, à chaud (`reasoning=False` + découpage) | 13,6 s |
| 2026-12-08 | `qwen3:4b`, `MAX_TOKENS = 256` | réponse complète de justesse ; coupée dans un autre essai où le raisonnement était plus long |
| 2026-12-08 | Sortie structurée, raisonnement activé, thème libre | échec : boucle arrêtée par Ollama (« token repeat limit ») |
| 2026-12-08 | Sortie structurée, raisonnement désactivé, thème libre | 2,3 s, mais raisonnement caché dans le thème (68 s) et intentions fausses |
| 2026-12-08 | Sortie structurée, raisonnement désactivé, thèmes fermés, prompt + exemples | **1,5 s à chaud** (3,8 s à froid), 3 intentions sur 3 correctes |
| 2026-12-08 | Graphe complet avec le vrai `analyse_node` | « météo » → `hors_sujet` ; « renouveler mon passeport » → `repondu` |
| 2026-12-09 | Suite de tests après l'ajout de `chromadb` | 4,96 s à froid, 0,80 s à chaud (chargement de `chromadb`) |
| 2026-12-09 | Ingestion (`scripts/ingerer.py`) | 27 618 morceaux Particuliers, moins d'une minute (dataset déjà en cache), base de 324 Mo |
| 2026-12-09 | Recherche avec le vecteur de `F1_1` | sans filtre : `F1_1` 1,0, `F1_2` 0,969, `F1_3` 0,955 ; avec `theme_logement` : `F22158_1` 0,582, `F10752_2` 0,58 |
| 2026-12-09 | BGE-M3 via Ollama contre le vecteur du dataset (`F1_1`) | similarité 1,0 ; 7,63 s à froid ; question 0,06 s à chaud |
| 2026-12-09 | Graphe réel, « Comment renouveler mon passeport ? » | 14,43 s à froid ; `demarche`, `papiers` ; 1er candidat F21091 « Renouvellement du passeport d'un majeur » (0,790) ; **2 candidats seulement** |
| 2026-12-09 | Graphe réel, « Comment déclarer un changement d'adresse ? » | 5,85 s à chaud ; `papiers` ; candidats hors sujet (0,65-0,67 : changement de prénom, de destination d'un bâtiment…) |
| 2026-12-09 | Ablation du filtre (6 questions, A/B/C, voir ADR-018) | filtre : 0 victoire, 2 égalités, 4 défaites ; k = 50 : toujours 5 fiches |
| 2026-12-09 | Latence par étape (même expérience) | analyse : 10,19 s à froid, 1,62 à 3,57 s à chaud ; recherche : 6,48 s à froid, 0,07 à 0,30 s à chaud (avec filtre : 0,17 à 0,21 s) |
| 2026-12-09 | `timings` du graphe réel, « passeport » (à froid) | total 15,26 s : analyse 10,12 s, retrieval 5,14 s, autres ~0 s |
| 2026-12-09 | `timings`, « loyer » (à chaud) | total 3,81 s : analyse 3,68 s (97 %), retrieval 0,13 s |
| 2026-12-09 | `timings`, « météo » (hors sujet) | total 1,48 s : analyse 1,48 s, reponse ~0 s (pas de recherche) |
| 2026-12-09 | Graphe entièrement réel, « passeport » | `repondu` en 1 tentative mais **mauvaise fiche** : F37904 « Je vis à l'étranger » (cas Canada, Portugal) au lieu de F21091, pourtant 1re de la recherche ; total 18,13 s dont sélection 12,02 s |
| 2026-12-09 | Graphe entièrement réel, « loyer » | `repondu`, F38531 (aides pour payer son loyer), citation pertinente ; total 17,72 s dont sélection 11,78 s |
| 2026-12-09 | Graphe entièrement réel, « naissance » | **escalade** après 2 tentatives : « La citation n'existe pas mot pour mot dans la fiche F31217 » ; sélection 12,98 s (dernier passage seulement) |
| 2026-12-09 | Recherche dans le graphe complet | 2,2 à 2,6 s au lieu de 0,13 s (hypothèse : Ollama décharge et recharge `bge-m3` entre les modèles) |
| 2026-12-10 | Réponse finale, « loyer » | F38531, citation sur l'aide au logement (APL, ALS, ALF), lien vers la fiche : correct |
| 2026-12-10 | Réponse finale, « carte grise d'occasion » | **mauvaise fiche** : F1480 « Carte grise : hériter d'un véhicule » au lieu de F1050 « immatriculer un véhicule d'occasion », pourtant 1re de la recherche |
| 2026-12-10 | Réponse finale, « météo » | refus poli |
| 2026-12-11 | Évaluation de référence, 28 questions (`scripts/evaluer.py`), 2 lancements identiques (`temperature=0`) | intention 26/28 ; recherche 26/27 (bonne fiche parmi les candidats), 25/27 (en tête) ; sélection 20/27 (bonne fiche et citation acceptée) ; escalades 2/27 |
| 2026-12-11 | Échecs de la sélection (7) | 4 fiches voisines choisies (passeport → F37904, carte grise → F1480, chômage après démission → F2883, prime d'activité → F33375) ; 2 citations refusées (naissance, APL) ; 1 erreur d'analyse (voisins bruyants classé hors sujet) |
| 2026-12-11 | Cause de l'escalade « naissance » (texte lu dans la base) | le modèle a sauté une phrase du milieu (« Elle permet d'établir l'acte de naissance de l'enfant. ») et recollé les deux autres ; pas d'espace insécable |
| 2026-12-11 | Temps moyen de l'évaluation | 89 s puis 115 s par question (18 s lors de l'essai du 9 décembre) : cause liée à la machine, à enquêter (`ollama ps`, mémoire, alimentation) |
| 2026-12-11 | Analyse seule, prompt d'origine (33 questions) | ambiguës reconnues 1/6 ; précises bien classées 26/27 ; clarifications inutiles 0 ; hors sujet à tort 1 |
| 2026-12-11 | Analyse seule, option A (définition et exemples) | ambiguës reconnues 1/6 ; précises bien classées 24/27 ; clarifications inutiles 3 ; hors sujet à tort 0 |
| 2026-12-12 | Scores de similarité (9 questions, 10 fiches) | tous entre 0,60 et 0,79 ; « transports en commun » 0,686 contre « usage de drogues » 0,685 ; écart 1re-2e : association 0,090, passeport 0,016, carte de séjour 0,001 |
| 2026-12-12 | Reranker `bge-reranker-v2-m3` (27 questions précises, 10 fiches) | 1re fiche correcte 26 → 18 ; 9,8 s par question |
| 2026-12-12 | Titres seuls et fusion RRF (27 questions précises) | morceaux 26, titres 13, fusion 21 ; 2 897 titres vectorisés en 210 s (par lots de 64) |
| 2026-12-12 | Banc d'essai v1 (300 questions) | bonne fiche 1re : 260 (87 %) ; dans les 3 : 292 ; dans les 5 : 294 ; dans les 8 : 296 (99 %) ; 0,11 s par question ; résultat identique au second lancement |
| 2026-12-12 | Évaluation complète, 3 fiches, le modèle choisit (27 questions précises) | sélection 20/27 ; escalades 2 ; temps moyen 41,9 s |
| 2026-12-12 | Évaluation complète, ADR-021 (1re fiche, citation seule) | sélection 22/27 ; escalades 3 (loyer, licenciement, chômage) ; temps moyen 26,0 s |
| 2026-12-12 | Évaluation complète, ADR-028 (espaces, titre étiqueté) | sélection 25/27 ; escalades 0 ; temps moyen 31,3 s ; échecs restants : analyse (voisins bruyants classés hors sujet) et recherche (prime d'activité hors des 3) |
| 2026-12-13 | Évaluation complète, ADR-030 (3 morceaux par fiche) | sélection 25/27 ; escalades 0 ; temps moyen 58,0 s (25 à 40 s au début, 80 à 154 s à la fin) |
| 2026-12-08 | Exploration du dataset (streaming, colonnes `doc_id`, `audience`, `theme` seulement) | 35 850 morceaux, 3 565 fiches, 23 thèmes ; Particuliers 2 792, Professionnels 668, les deux 105 |

Observations sur le modèle seul (`ollama run qwen3:4b`) : raisonnement très long, boucle de
répétition, coût annoncé de 10 € au lieu de 25 €, obligation de passer par la police (fausse dans
le cas général), et attribution de ces informations à service-public.fr (hallucination de source).

---

## 4. Limites connues

- **Une seule clarification** : si la précision de l'utilisateur reste vague, le graphe cherche quand
  même ; la validation empêche une réponse fausse, l'utilisateur reçoit alors une escalade.
- **Latence** : environ 1,5 s pour `analyse` avec la sortie structurée (14 s avec le raisonnement).
- **Qualité de l'analyse** : vérifiée sur 3 questions seulement ; un jeu d'évaluation reste à construire.
- **Nœuds factices** : `retrieval` et `selection` utilisent encore des règles factices.
- **Périmètre** : les fiches réservées aux Professionnels (668) ne sont pas couvertes.
- **Classification par thème peu fiable** : 3 erreurs sur 6 questions (ADR-018). Sans effet sur la
  recherche depuis la suppression du filtre, mais à corriger avant toute réutilisation du thème.
- **Latence dominée par l'analyse** : à chaud, analyse 1,6 à 3,6 s, recherche 0,07 à 0,3 s ; à froid,
  analyse 10,2 s et première recherche 6,5 s (chargement des modèles et de la base).
- **3 morceaux lus** : le modèle reçoit les 3 morceaux de la 1re fiche les plus proches de la
  question, pas la fiche entière ; une réponse située ailleurs n'est pas citable.
- **Pertinence des citations non mesurée** : l'évaluation vérifie la fiche et l'existence de la
  citation ; l'utilité de la citation n'est jugée qu'à la main.
- **Erreurs de recopie dans les énumérations** : un élément sauté entraîne deux refus et une escalade.
- **Au moins une fiche supposée** : `selection` lit `candidats[0]` ; une base vide provoquerait une
  `IndexError` (impossible avec la base actuelle).
- **Citation vide acceptée** : `""` est contenue dans tout texte ; la validation ne la refuse pas.
- **Plus de rattrapage d'une erreur de la recherche** : depuis l'ADR-021, si la 1re fiche est mauvaise,
  la réponse l'est aussi (la validation vérifie l'exactitude, pas la pertinence).
- **Artefacts du texte source** : espaces orphelines laissées par les liens retirés (« MSA ) »).
- **Validation de l'exactitude, pas de la pertinence** : une citation exacte peut venir d'une fiche
  qui ne répond pas à la question (passeport → F37904, cas des Français à l'étranger).
- **Citations recollées** : le modèle peut sauter une phrase et recoller les autres, ce que la
  validation refuse à juste titre (aucun cas depuis l'ADR-028).
- **Analyse** : une question précise classée hors sujet (voisins bruyants) et une question ambiguë
  classée précise (renouveler son titre de séjour) ; la clarification ne s'est déclenchée sur aucune
  des 28 questions.
- **Temps de l'évaluation très variable** (18 s puis 89 s et 115 s par question, à code identique) :
  à enquêter avant toute mesure de latence.
- **Latence d'environ 18 s par question**, dont environ 12 s pour la sélection (`qwen3:8b`).
- **Chronométrage des boucles** : une étape traversée deux fois ne garde que sa dernière durée ; le
  total sous-estime le coût des nouvelles tentatives (environ 31 s réels pour « naissance »).
- **Démarrage à froid d'environ 15 s** (chargement des modèles et de la base) : prévoir un appel de
  préchauffage au démarrage du serveur lors du déploiement.
- **Durée de l'analyse variable** (1,5 à 3,7 s à chaud selon la question) : cause à étudier.
- **Windows bloque `pytest.exe`** (Contrôle intelligent des applications : lanceur non signé). Lancer
  les outils par Python : `uv run python -m pytest`, `uv run python -m ruff`.
- **Ollama et les très gros lots** : 2 897 textes envoyés en une requête font planter le moteur de
  calcul ; envoyer par lots (64).
- **Poids de `chromadb`** : 51 bibliothèques (dont `onnxruntime`, `opentelemetry`) et environ 4 s de
  chargement à froid ; à surveiller pour l'image Docker et la latence de démarrage.

---

## 5. Avancement

| Étape | Contenu | Commit |
|---|---|---|
| 1-2 | Projet uv, Git, `.gitignore`, `.gitattributes`, dépôt GitHub privé | `4982f8f` |
| 3 | `config.py` (Pydantic, `SecretStr`) et ses tests | `ec4545b`, `3af2191`, `2336b9b` |
| 4 | `state.py` | `119e101` |
| 5.1-5.4 | Squelette du graphe, routage hors sujet | `caa6b1a` |
| 5.5 | `validation_node`, boucle sélection-validation, escalade | `1f2e1b5`, `3994eef` |
| 5.5 | `MAX_TENTATIVES` configurable | `350f090` |
| 5.6 | `clarify_node` avec pause (`interrupt`, checkpointer) | `ab657a8` |
| 6 | Installation d'Ollama ; `llm.py` (fabrique Ollama/Groq) | `46e7c51` |
| — | Journal de développement | `bc22e7d` |
| 7 | Vrai `analyse_node` (sortie structurée, prompt few-shot), injection de dépendance, fixture | `bdf51e2` |
| 8.1-8.2 | Exploration du dataset, groupe de dépendances `ingestion` (`datasets`), ADR-012 et ADR-013 | `bd387a9`, `d8871a7` |
| 8.3a | `Theme` complété (`loisirs`, `associations`) ; `convertir_themes` (TDD, 6 tests) | `821c153` |
| 8.3b | `est_pour_particuliers` : filtre sur la colonne `audience` (TDD, 4 tests) | `e92f514` |
| 8.3c | `preparer_ligne` : ligne du dataset → entrée Chroma (TDD, 5 tests), ADR-014 | `258d465` |
| 8.3d | `langchain-chroma`, `chromadb` ; `remplir_collection` (lots, `upsert`, 5 tests avec Chroma en mémoire) ; script d'ingestion ; ADR-015 | `0d52369`, `df9641f`, `526ae46` |
| 8.4a | Expérience BGE-M3 via Ollama ; `embedding_model = "bge-m3"` ; fabrique `get_embeddings()` (1 test) ; ADR-016 | `2188d18` |
| 8.4b | `construire_filtre` : thème → filtre Chroma, pas de filtre pour `autre` ou `None` (TDD, 3 tests) | `35698f9` |
| 8.4c | `regrouper_par_fiche` : meilleur morceau par `doc_id`, au plus `top_k` fiches, score = 1 − distance (TDD, 5 tests) | `35aa1db` |
| 8.4d | Vrai `retrieval_node` (vector store injecté, `MORCEAUX_PAR_FICHE`, 3 tests) ; ADR-017 ; pas encore branché dans le graphe | `52f9ffa` |
| 8.4e | `retrieval_node` branché dans `build_graph` (`vector_store` injecté, fixture `VectorStoreDeuxFiches`) ; premier essai réel de bout en bout | `8ab91ae` |
| 8.5 | Expérience filtre et k ; suppression du filtre de thème, `MORCEAUX_PAR_FICHE = 10` ; ADR-018 | `dfb287a` |
| 8.6 | `chronometrer` (2 tests) ; chaque nœud chronométré dans `build_graph` (1 test) ; ADR-019 | `e7dce12` |
| 8.7 | Vrai `selection_node` : `construire_messages` (4 tests), nœud et sortie structurée (2 tests), branchement, fixture `composants` ; premier essai entièrement réel ; ADR-020 | `1be1179`, `a50f4e2`, `c48dae8` |
| 9 | Vrai texte de réponse : titre de la fiche, citation entre guillemets, lien (2 tests) | `d75e257` |
| 10 | Jeu d'évaluation (28 questions, fiches attendues choisies à la main) et `scripts/evaluer.py` ; évaluation de référence ; ADR-021 décidé | `9cc1524` |
| 11 | 5 questions ambiguës ajoutées (33 au total), `scripts/evaluer_analyse.py` ; option A testée et abandonnée ; ADR-022 | `fac5402`, `5fdb76a` |
| 12 | Autres fiches proposées sous la réponse (2 tests) ; ADR-023 | `abe4da9` |
| 13 | Expériences sur la recherche (scores, reranker, titres, fusion, v1) ; ADR-024 et ADR-025 | — (brouillons, non versionnés) |
| 14 | Banc d'essai de 300 questions de la v1, `scripts/evaluer_recherche.py` ; ADR-026 | `c41d9c3`, `2f959f5` |
| 15 | La recherche choisit la fiche, le modèle extrait seulement la citation ; ADR-021 implémenté | `7193e31` |
| 16 | 3 fiches candidates par défaut ; ADR-027 | `e16cee8` |
| 17 | Diagnostic des escalades, espaces ignorés dans la validation, titre et texte étiquetés ; ADR-028 | `4ddf447` |
| 18 | Interface en ligne de commande (4 tests) ; ADR-029 | `00087b9` |
| 19 | 3 meilleurs morceaux réunis par fiche ; ADR-030 | `dec5ea6` |
| 20 | Escalade avec la fiche trouvée (3 tests) ; ADR-031 | `23b25dd` |
| 21 | README | *à venir* |

Tests : 77 (analyse 2, chrono 2, CLI 4, config 7, escalade 3, graphe 7, ingestion 15, remplissage 5, LLM 3, réponse 4, retrieval 10, sélection 9, validation 6).

---

## 6. Pistes futures (recherche)

Notées le 11 décembre, à envisager si des questions plus difficiles mettent la recherche en échec :
contextualisation de la question avec l'historique des échanges, *multi-query retrieval* (générer
plusieurs reformulations et fusionner les résultats), HyDE (*Hypothetical Document Embeddings* :
chercher les fiches proches d'une réponse hypothétique générée par le modèle plutôt que de la
question). Reranker (`bge-reranker-v2-m3`) pour reclasser les fiches candidates. Fine-tuning de type
RAFT d'un petit modèle combiné au RAG : exemples tirés de `related_questions`, réponses d'un modèle
professeur filtrées par la validation, évaluation sur le jeu de référence.

## 7. Prochaines étapes

1. Nettoyage : thème de l'analyse inutilisé ; refuser une citation vide.
2. Rendre le dépôt public.
3. Optionnel : mesurer la pertinence des citations (jugement manuel ou par un modèle) ; questions
   ambiguës (option B, ADR-022) ; faux hors sujet de l'analyse ; lenteur de l'évaluation ;
   indiquer au modèle où sa citation diverge.
4. Éventuellement : déploiement (hors Hugging Face).
