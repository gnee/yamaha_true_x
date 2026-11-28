# Protocole local des barres True X

Relevé le 28 novembre 2026 sur une SR-X40A (micrologiciel 1.8.010000), à partir
de l'application Android « Sound Bar Controller » (`com.wifiaudio.Yamaha`) et
d'essais sur la barre.

## Réglages : `lp.asp` en HTTPS

- Port 443, serveur Boa. La barre exige un certificat client : celui, public, de
  la famille LinkPlay, fourni par la bibliothèque `python-linkplay`. Le
  certificat du serveur n'est pas vérifiable.
- Requêtes `GET https://<barre>/lp.asp?dst=…&iface=…[&obj=…]&method=…[&payload=<JSON>]`.
- Une méthode inconnue répond `{"ret":"failed","reason":"method unreachable"}`
  après 8 secondes, et bloque le serveur pendant ce temps.
- Une commande acceptée renvoie l'état d'avant ; le nouvel état est lisible une
  à deux secondes plus tard.

| Cible | Méthode | Charge utile |
|---|---|---|
| `linkplay.system` | `getInfo` | `{"name":"none"}` |
| `linkplay.adk`, objet `/qti/iotsys/soundSetting` | `getSoundSetting` | `{}` |
| | `setPowerSaving` | `{"powerSaving":true}` allume, `false` met en veille |
| | `setSoundProgram` | `{"soundProgram":"MOVIE"}` : `STEREO`, `STANDARD`, `MOVIE`, `GAME`, `ALLMODE` |
| | `setSoundPath` | `{"soundPath":"TV"}` : `TV`, `HDMI`, `Bluetooth`, `WiFi` |
| | `setClearVoice` | `{"clearVoice":true}` |
| | `setBassExtension` | `{"bassExtension":true}` |
| `linkplay.adk`, objet `/qti/iotsys/allplay` | `getAllplaySetting` | aucune |
| | `setSubwooferVolume` | `{"subwooferVolume":"4"}` |
| | `setSurroundLVolume` | `{"surroundLVolume":"5"}` |
| | `setSurroundRVolume` | `{"surroundRVolume":"5"}` |

Particularités constatées :

- `setSoundProgram` attend des majuscules, alors que la lecture renvoie
  `Movie`, `AllMode`… Une valeur mal écrite (`Game`) fait basculer en `AllMode`.
- Les volumes d'enceintes vont de −10 à +10 ; au-delà, la barre borne la valeur.
  En veille, elle ignore ces commandes.
- `nightMode` est lu mais sa commande n'a pas été cherchée.
- Toutes les commandes du tableau ont été essayées sur la barre ; la dernière,
  `setBassExtension`, depuis Home Assistant.

## Volume principal : UPnP

Service `RenderingControl:1` sur `http://<barre>:49152/upnp/control/rendercontrol1`,
actions `GetVolume`, `SetVolume`, `GetMute`, `SetMute`, canal `Master`, volume de
0 à 100.

## Découverte

Annonce mDNS `_yamaha-linkplay._tcp.local.`.
