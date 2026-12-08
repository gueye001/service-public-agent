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

| Nœud | Rôle | LLM | État |
|---|---|---|---|
| `analyse` | Intention (`demarche` / `hors_sujet` / `vague`) et thème | oui | factice |
| `clarify` | Demande une précision et met le graphe en pause (`interrupt`) | non | mécanisme définitif, question factice |
| `retrieval` | 5 fiches candidates depuis Chroma | non | factice |
| `selection` | Choisit une fiche et une citation | oui | factice |
| `validation` | Vérifie le choix (fiche candidate, citation mot pour mot) | non | **définitif** |
| `reponse` | Réponse finale ou refus poli | non | statut définitif, texte factice |
| `escalade` | Message honnête après échecs répétés | non | **définitif** |

### Le state (`state.py`)
`question`, `question_recherche`, `intention`, `theme`, `question_clarification`,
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
La comparaison avec la v1 est reportée.

**ADR-006 — Environnement.** VS Code en local, terminal PowerShell.

**ADR-007 — Latence.** Métrique de premier plan : durée de chaque nœud (`timings`), p50/p95,
à froid et à chaud.

**ADR-008 — Clarifications multiples.** Une seule clarification pour le MVP. Avec le vrai
`analyse_node`, ajouter un cycle `clarify → analyse` limité par `MAX_CLARIFICATIONS`.

**ADR-009 — Raisonnement de Qwen3.** `reasoning=False` et `/no_think` ne désactivent pas la
réflexion de Qwen3 (problème connu). Décision : `reasoning=True`, LangChain sépare le raisonnement
(`additional_kwargs["reasoning_content"]`) de la réponse (`.content`). `MAX_TOKENS = 1024`.
Comparaison avec un découpage après `</think>` : même latence, solution officielle retenue.

---

## 3. Mesures

| Date | Mesure | Résultat |
|---|---|---|
| 2026-12-08 | `qwen3:4b`, question simple, à froid (`reasoning=True`) | 15,6 s |
| 2026-12-08 | `qwen3:4b`, question simple, à chaud (`reasoning=True`) | 13,7 s (≈ 850 caractères de raisonnement) |
| 2026-12-08 | `qwen3:4b`, question simple, à chaud (`reasoning=False` + découpage) | 13,6 s |
| 2026-12-08 | `qwen3:4b`, `MAX_TOKENS = 256` | réponse complète de justesse ; coupée dans un autre essai où le raisonnement était plus long |

Observations sur le modèle seul (`ollama run qwen3:4b`) : raisonnement très long, boucle de
répétition, coût annoncé de 10 € au lieu de 25 €, obligation de passer par la police (fausse dans
le cas général), et attribution de ces informations à service-public.fr (hallucination de source).

---

## 4. Limites connues

- **Une seule clarification** : si la précision de l'utilisateur reste vague, le graphe cherche quand
  même ; la validation empêche une réponse fausse, l'utilisateur reçoit alors une escalade.
- **Latence** : le raisonnement de Qwen3 coûte environ 14 s par appel sur le PC de développement.
- **Nœuds factices** : `analyse`, `retrieval` et `selection` utilisent encore des règles factices.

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

Tests : 19 (config 7, graphe 6, LLM 2, validation 4).

---

## 6. Prochaines étapes

1. **Étape 7** : vrai `analyse_node` (prompt, sortie structurée Pydantic, tests avec un faux LLM,
   mesure de latence).
2. Ingestion : dataset `AgentPublic/service-public` → documents → BGE-M3 → Chroma.
3. Vrai `retrieval_node`, puis vrai `selection_node`.
4. `SEUIL_SCORE` dans la config et 3e vérification de `validation_node`.
5. Mesure des `timings`, CLI, benchmark, FastAPI, déploiement.
6. README avec une section « Limites connues ».
