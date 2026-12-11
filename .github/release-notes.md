See [CHANGELOG.md](https://github.com/schwwaaa/obs-relay/blob/main/CHANGELOG.md) for what changed.

## Downloads

| File | For |
|---|---|
| `obs-relay-macos-arm64` | Macs with Apple silicon (M1 and later) |
| `obs-relay-windows-x64.exe` | Windows 10/11 |
| `obs-relay-linux-x64` | Linux |
| `obs_relay-*.whl` | Python 3.10+: `pip install obs_relay-*.whl` |

These are command-line programs. They are not signed yet.

- **macOS:** in Terminal, in the folder you downloaded to:
  `xattr -d com.apple.quarantine obs-relay-macos-arm64 && chmod +x obs-relay-macos-arm64 && ./obs-relay-macos-arm64 start`
- **Windows:** if SmartScreen appears, choose **More info → Run anyway**, then run `obs-relay-windows-x64.exe start` in a terminal.
- **Linux:** `chmod +x obs-relay-linux-x64 && ./obs-relay-linux-x64 start`

By default obs-relay only accepts control from the same computer. See the README's *Security* section to use a phone, tablet or TouchOSC.
