# Yamaha True X Sound Bar pour Home Assistant

Intégration locale pour les barres de son Yamaha True X (SR-X40A, et sans doute
SR-X50A), avec leurs satellites et leur caisson sans fil. Aucun service en ligne
n'est utilisé.

Ces barres ne sont reconnues ni par l'intégration LinkPlay de Home Assistant ni
par `yamaha_soundbar` : elles n'acceptent pas les commandes `httpapi.asp`
habituelles. Cette intégration utilise l'interface dont se sert l'application
Yamaha « Sound Bar Controller ».

## Ce qu'elle fournit

| Entité | Rôle |
|---|---|
| Lecteur multimédia | allumer, mettre en veille, volume, sourdine, entrée (TV, HDMI, Bluetooth, WiFi), programme sonore (Stereo, Standard, Movie, Game, AllMode) |
| Nombre « Volume du caisson » | de −10 à +10 |
| Nombres « Volume du satellite gauche / droit » | de −10 à +10 |
| Interrupteurs « Voix claire » et « Extension des basses » | activer ou couper |

Les volumes d'enceintes sont indisponibles quand la barre est en veille ou que
l'enceinte n'est pas connectée : la barre ignore alors ces réglages.

L'état est relu toutes les 10 secondes, et 2 secondes après chaque commande.

## Installation

1. Avec HACS : menu → « Dépôts personnalisés », ajouter l'adresse de ce dépôt
   avec le type « Intégration », puis télécharger « Yamaha True X Sound Bar ».
   Sans HACS : copier le dossier `custom_components/yamaha_true_x` dans le
   dossier `config/custom_components` de Home Assistant.
2. Redémarrer Home Assistant.
3. La barre est proposée automatiquement dans Paramètres → Appareils et services.
   Sinon : Ajouter une intégration → « Yamaha True X Sound Bar », puis saisir
   son adresse IP.

Donner à la barre une adresse IP fixe dans le routeur.

## Vérifier une barre sans Home Assistant

```
python -m venv .venv
.venv/bin/pip install -r requirements-test.txt
.venv/bin/python scripts/probe.py 192.168.1.20             # lecture seule
.venv/bin/python scripts/probe.py 192.168.1.20 --exercise  # change des réglages puis les remet
.venv/bin/python -m pytest
```

## Fonctionnement

Voir [docs/protocole.md](docs/protocole.md).

Testé sur une SR-X40A, micrologiciel 1.8.010000, avec deux WS-X1A et un SW-X100A,
sous Home Assistant.

Projet indépendant, sans lien avec Yamaha ni avec Home Assistant.

## Licence

MIT, voir [LICENSE](LICENSE).
