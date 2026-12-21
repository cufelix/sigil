# vhs docs/demo.tape    (run after scripts/install.sh, with proverif in $PATH)
Output docs/demo.gif
Output docs/demo.mp4
Set FontSize 22
Set Width 1200
Set Height 780
Set Padding 36
Set Theme { "background": "#0f1412", "foreground": "#d7e0db", "cursor": "#5fd7af", "black": "#0f1412", "red": "#ff5f5f", "green": "#5fd7af", "yellow": "#e5c07b", "blue": "#7aa2c8", "magenta": "#b39ac8", "cyan": "#7ac8b8", "white": "#d7e0db", "brightBlack": "#6c6c6c", "brightRed": "#ff5f5f", "brightGreen": "#5fd7af", "brightYellow": "#e5c07b", "brightBlue": "#7aa2c8", "brightMagenta": "#b39ac8", "brightCyan": "#7ac8b8", "brightWhite": "#ffffff" }
Set TypingSpeed 45ms
Env PS1 "$ "
Hide
Type "clear"
Enter
Show
Type "# the real sensor of this laptop"
Enter
Type "sigil doctor"
Enter
Sleep 4s
Type "clear"
Enter
Type "# what enrolling looks like (simulated)"
Enter
Type "sigil demo"
Enter
Sleep 7s
Type "clear"
Enter
Type "# the protocol, against an attacker on the USB cable"
Enter
Type "proofs/protocol.sh"
Enter
Sleep 5s
Type "# the parser, recorded output of proofs/run.sh"
Enter
Type "cat proofs/result.txt"
Enter
Sleep 5s
Type "clear"
Enter
Type "# replay of a real 1c7a:0582, and forged handshakes"
Enter
Type "meson test -C .work/build fpi-sdcp egismoc | grep -E 'OK|FAIL'"
Enter
Sleep 14s
