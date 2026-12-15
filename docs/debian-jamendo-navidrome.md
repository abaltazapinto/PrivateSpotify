# Debian + Jamendo + Nextcloud + Navidrome

## Estado em 2026-12-15

- Transferência de 26 MP3 em dois lotes (15 + 11), 131 356 131 bytes de áudio no total, sem erros apresentados.
- Novos álbuns visíveis no Navidrome; reprodução demonstrada no navegador.
- 23 músicas na playlist, segundo o utilizador; não é uma contagem independente de todas as faixas indexadas.
- [Jamendo](https://www.jamendo.com/) é a fonte de downloads autorizados; ver [SOURCES.md](../SOURCES.md).
- [Inventário dos lotes](../inventory/imports/2026-12-15-jamendo.md). Não confundir com o inventário completo do servidor.

## Arquitetura

```text
Jamendo (download autorizado)
  -> ~/Documents/MySpotify (originais)
  -> ~/Music/PrivateSpotify/library/incoming
  -> ffprobe / organização por artista e álbum
  -> ~/Music/PrivateSpotify/library/ready
  -> rsync sobre SSH/Tailscale
  -> /srv/music/Clássica Piano e Cinemática (Raspberry Pi)
  -> Navidrome / playlist Piano & Cinematic
```

A pasta ~/Music/PrivateSpotify é uma ligação simbólica para a biblioteca existente no Nextcloud, que contém docs/, inventory/, library/ e .git. Não criar uma biblioteca Git paralela. Guardar áudio no Nextcloud/Raspberry Pi, nunca no Git. Não publicar credenciais ou detalhes atuais da rede privada neste repositório público.

## Preparação

Debian: ffprobe (ffmpeg), rsync e Tailscale. Raspberry Pi: rsync, SSH, Tailscale e Navidrome em Docker Compose.

```bash
sudo apt install ffmpeg rsync
```

Se o symlink ainda não existir, definir NEXTCLOUD_LIBRARY com o caminho real da biblioteca sincronizada e criar a ligação:

```bash
mkdir -p "$HOME/Music" && ln -s "$NEXTCLOUD_LIBRARY" "$HOME/Music/PrivateSpotify"
```

Identificar o IP atual com tailscale status, e definir PI_SSH com utilizador@IP antes dos comandos remotos. O IP antigo do guia deixou de funcionar. Confirmar ligação e permissões:

```bash
ssh "$PI_SSH" 'command -v rsync && test -w "/srv/music/Clássica Piano e Cinemática" && echo READY'
```

Nesta sessão a pasta de categoria pertencia a root; mudou-se apenas o proprietário do diretório principal para o utilizador SSH, sem alterações recursivas. Não repetir se já tiver permissão de escrita.

## Importação em lote — procedimento utilizado

1. Descarregar MP3 autorizados para ~/Documents/MySpotify.
2. Comparar SHA-256 com os ficheiros em ready e copiar apenas novos conteúdos para incoming.
3. Validar presença de áudio e tags artist/title com ffprobe. Organizar por artista/álbum; usar Singles como pasta se a tag album estiver ausente. Preservar bytes, capas, créditos e licenças.
4. Registar os caminhos relativos movidos num manifesto delimitado por NUL.
5. Transferir exclusivamente os caminhos desse manifesto por rsync.

Comandos utilizados (Bash, uma linha por ação):

```bash
known=$(find "$HOME/Music/PrivateSpotify/library/ready" -type f -iname '*.mp3' -exec sha256sum {} + | cut -d ' ' -f1); for f in "$HOME"/Documents/MySpotify/*.mp3; do hash=$(sha256sum < "$f"); grep -Fxq "${hash%% *}" <<< "$known" || rsync -tv --ignore-existing -- "$f" "$HOME/Music/PrivateSpotify/library/incoming/"; done
```

Não regenerar o manifesto antes de concluir ou recuperar o lote pendente (a criação trunca a lista). Os originais ficam preservados.

```bash
batch="$HOME/Documents/MySpotify/.navidrome-batch.list"; : > "$batch"; for src in "$HOME"/Documents/MySpotify/*.mp3; do f="$HOME/Music/PrivateSpotify/library/incoming/$(basename "$src")"; [ -f "$f" ] || continue; artist=$(ffprobe -v error -show_entries format_tags=artist -of default=nw=1:nk=1 "$f" | tr '/' '_'); album=$(ffprobe -v error -show_entries format_tags=album -of default=nw=1:nk=1 "$f" | tr '/' '_'); title=$(ffprobe -v error -show_entries format_tags=title -of default=nw=1:nk=1 "$f" | tr '/' '_'); audio=$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_type -of default=nw=1:nk=1 "$f"); case "$artist" in ""|.|..) continue;; esac; case "$album" in ""|.|..) album=Singles;; esac; rel="$artist/$album/$artist - $title.mp3"; [ -n "$title" ] && [ "$audio" = audio ] && mkdir -p "$HOME/Music/PrivateSpotify/library/ready/$artist/$album" && mv -nv -- "$f" "$HOME/Music/PrivateSpotify/library/ready/$rel" && [ ! -e "$f" ] && printf '%s\0' "$rel" >> "$batch"; done
```

```bash
rsync -rtv -s --ignore-existing --from0 --files-from="$HOME/Documents/MySpotify/.navidrome-batch.list" "$HOME/Music/PrivateSpotify/library/ready/" "$PI_SSH:/srv/music/Clássica Piano e Cinemática/"
```

Limitações: SHA-256 deteta igualdade byte a byte, não gravações equivalentes com tags/encodings diferentes. O conjunto known não é atualizado durante o lote. --ignore-existing não confirma igualdade do conteúdo remoto. Rever colisões de nomes e ficheiros ignorados. Não eliminar originais. A automatização permanente deverá melhorar erros, duplicados intralote, recuperação e integridade. Estes comandos documentam o procedimento utilizado, não um script robusto já testado para todos os casos.

## Navidrome e inventário

Abrir http://<IP-Tailscale>:4533, atualizar interface e consultar Albums > Recently Added. Se necessário, executar scan da biblioteca. Em Songs, selecionar as faixas e usar Add to Playlist na playlist existente; evitar playlists com nomes duplicados. A pasta de género não cria automaticamente uma playlist. Sem tag album, Navidrome pode apresentar Unknown Album apesar da pasta Singles.

O inventário real deve ser gerado a partir de /srv/music via SSH, não a partir da lista de desejos ou de ready. A lista original do Spotify é inventory/My Spotify Library.txt. O catálogo do servidor é inventory/navidrome_current_files.txt. Ver [comando de inventário](git_inventory_workflow.md#comando-importante--consultar-o-inventário-real). Atualizar o catálogo antes de selecionar mais músicas.

## Pendentes

- Catálogo reconciliado com o servidor em 2026-12-15: 37 ficheiros. Falta reconciliar a composição exata da playlist.
- Atualizar configuração local com o novo IP.
- Criar import-music.sh com manifesto persistente, validação, recuperação e testes.
- Avaliar playlists M3U automáticas; ainda não implementadas.
