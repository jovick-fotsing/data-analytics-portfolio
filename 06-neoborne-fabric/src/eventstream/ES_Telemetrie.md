# ES_Telemetrie — Eventstream

> Configuration relevée le 16/12/2026. Capture : `captures/46`.

## Le canevas

```
Source              Stream                  Operator    Stream              Destination
NeoBorne_Bornes ──→ ES_Telemetrie-stream ──→ Filter ──→ telemetrie_valide ──→ Vers_Alertes
```

| Élément | Nom | Type |
|---|---|---|
| Source | `NeoBorne_Bornes` | Point de terminaison personnalisé |
| Flux par défaut | `ES_Telemetrie-stream` | Stream |
| Opérateur | `Filter` | Filter |
| Flux dérivé | `telemetrie_valide` | Stream |
| Destination | `Vers_Alertes` | Eventhouse `EH_Telemetrie` |

## La configuration du filtre

```
point_id est différent de N/A
```

Les bornes émettent parfois un événement sans identifiant (`N/A`). Le filtre les écarte
**avant** qu'ils n'atteignent l'Eventhouse : on ne stocke pas ce qu'on sait déjà
inutilisable.

Le flux dérivé `telemetrie_valide` porte le résultat du filtre. **11 293 événements**
envoyés par le simulateur pendant les tests.

## Ce qu'un Eventstream ne fait pas

**Il ne stocke rien.** C'est un tuyau : les événements passent, sont filtrés, et
atterrissent dans une destination qui, elle, stocke. Couper l'Eventstream ne perd pas
les données déjà arrivées dans `EH_Telemetrie`.

## Limite rencontrée : pas de pause sur une source personnalisée

Une source de type **point de terminaison personnalisé ne supporte ni la pause ni la
reprise** — vérifié dans la documentation Microsoft (*Custom endpoint / Source /
Supports Pause and Resume : No*). Le seul moyen d'arrêter le flux est **d'arrêter
l'émetteur**.

Un flux sans trafic cesse de consommer de la capacité au bout de 2 heures.

## Lien avec le reste du projet

Les requêtes KQL qui exploitent ces données sont dans `../kql/KQL_Supervision.kql`,
et le tableau de bord temps réel dans `../dashboard/dashboard-RTD_Supervision.json`.

> ⚠️ **Incident de sécurité, 14/12/2026.** La chaîne de connexion SAS de cette source
> a été exposée en clair dans une capture d'écran (`SharedAccessKey=...`). Elle a été
> identifiée et la capture n'a jamais quitté le poste. **Une chaîne de connexion SAS
> est un mot de passe** : elle ne doit figurer dans aucun fichier publié, aucune
> capture, aucune vidéo. La clé primaire doit être régénérée.
