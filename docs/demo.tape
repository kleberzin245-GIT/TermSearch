# Roteiro de demonstração (VHS)
# Gere com: vhs docs/demo.tape
# Requer: https://github.com/charmbracelet/vhs, ffmpeg e uma fonte mono.
# Dica: rode com o comando `termsearch` no PATH. Para a busca global ter
# resultados, abra alguns sites antes (ou aponte TERMSEARCH_DATA_DIR para
# uma pasta com histórico/pesquisas de exemplo).

Output docs/demo.gif

Set FontSize 16
Set Width 1100
Set Height 720
Set Padding 24
Set FontFamily "Noto Sans Mono"
Set Theme "Catppuccin Mocha"
Set TypingSpeed 55ms

Type "termsearch"
Enter
Sleep 2200ms

Type "q"
Enter
Sleep 900ms

Type "termsearch --version"
Enter
Sleep 900ms

Type "termsearch yt: lofi"
Enter
Sleep 1800ms

Type "termsearch gihtub"
Enter
Sleep 1800ms

Type "termsearch buscar python"
Enter
Sleep 2500ms

Enter
Sleep 1800ms

Type "termsearch config tema neon"
Enter
Sleep 900ms

Type "termsearch"
Enter
Sleep 2500ms
