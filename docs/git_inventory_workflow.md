# PrivateSpotify — Git e Inventário

## Regra principal

O Git guarda documentação, scripts e inventários. Não guarda ficheiros de música.

## Ficheiros importantes

- inventory/My Spotify Library.txt: lista original do Spotify
- inventory/navidrome_current_files.txt: músicas já existentes no Raspberry Pi/Navidrome

## Biblioteca real

As músicas reais ficam no Raspberry Pi em:

/srv/music

## Antes de adicionar música nova

1. Atualizar inventory/navidrome_current_files.txt a partir do Raspberry Pi.
2. Verificar se a música já existe nesse inventário.
3. Só depois processar metadata, copiar para /srv/music e fazer scan no Navidrome.

## Regra Git

Nunca adicionar ficheiros .m4a, .mp4, .mp3, .flac, .wav ou .ogg ao Git.

## Comando importante — consultar o inventário real

Executar no Debian (Bash). Usar o IP Tailscale atual do Raspberry Pi, obtido com `tailscale status`, na variável PI_SSH (utilizador@IP). O endereço privado não é publicado no Git.

```bash
ssh "$PI_SSH" 'cd /srv/music && find . -type f \( -iname "*.mp3" -o -iname "*.m4a" -o -iname "*.flac" -o -iname "*.wav" -o -iname "*.ogg" -o -iname "*.opus" \) -printf "%P\n" | sort'
```

O comando consulta o servidor sem alterar ficheiros, filtra extensões de áudio, apresenta caminhos relativos a /srv/music e ordena a lista. A saída é a referência para atualizar inventory/navidrome_current_files.txt, não a lista do Spotify ou as playlists.

Última reconciliação: 2026-12-15, 37 ficheiros (26 MP3 e 11 M4A), incluindo os 26 MP3 dos dois lotes Jamendo. A contagem refere-se a ficheiros, não necessariamente a faixas individuais ou membros de playlists.
