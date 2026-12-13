# Journal de développement — service-public-agent

Les décisions, expériences et leçons qui ont façonné le projet. Le fonctionnement, les résultats
et les limites connues sont présentés dans le [README](../README.md) ; le détail de chaque étape
reste dans l'historique Git.

---

## 1. Décisions clés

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

## 2. Pistes écartées

Mesurées puis abandonnées : filtre par thème, reranker `bge-reranker-v2-m3`, recherche par titres,
fusion RRF, exemples d'ambiguïté dans le prompt, modèles payants.

---

## 3. Leçons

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

## 4. Pièges techniques rencontrés

- Windows peut bloquer `pytest.exe` : lancer les outils avec `uv run python -m pytest`.
- Ollama plante si on lui envoie des milliers de textes d'un coup : envoyer par lots (64).
