# StarCraft - CmdPause

An independent StarCraft utility for tactical pause, keybinds, widescreen and selection of up to 48 units. See [README.txt](README.txt) for installation, usage and compatibility.

## Build

On Windows, install Python 3 and use PowerShell with the .NET Framework 4.x C# compiler available. Run `./build.ps1` from the repository root. The script downloads the pinned Python and Keystone distributions, checks their SHA-256 hashes, generates the native callback and compiles both C# programs into `build/package`. Internet access is required for the initial build. The game is not included.

## Code signing policy

This project is not currently signed. A future SignPath Foundation application will require review and approval. Release packages are built by GitHub Actions from this repository. Only project binaries are candidates for signing. Upstream components retain their own licenses and must not be signed with a project certificate. See [the signing policy](docs/CodeSigning.md).

## License

The project source is MIT licensed. Bundled Python and Keystone components retain their upstream licenses. See `licenses` and `THIRD_PARTY_NOTICES.md`. StarCraft and its assets belong to Blizzard Entertainment and are not distributed here.
