================================================================================
                    StarCraft - CmdPause - README
================================================================================
TABLE OF CONTENTS

 No. | Section
-----+-------------------------------------------------
 1 | FEATURES
 a |----- Tactical pause
 b |----- Keybinds
 c |----- Display and widescreen
 d |----- Offline play and LAN
 e |----- LAN gameplay
 f |----- Select up to 48 units
 2 | INSTALLATION INSTRUCTIONS
 3 | OVERVIEW & HOW TO USE
 a |----- Launcher and game selection
 b |----- Keybinds
 c |----- Tactical pause and menus
 d |----- Widescreen display
 e |----- Selecting up to 48 units
 4 | COMPATIBILITY & TROUBLESHOOTING
 5 | CREDITS, RIGHTS & DISCLAIMER
 6 | Licenses


--------------------------------------------------------------------------------
1. FEATURES
--------------------------------------------------------------------------------
 a |----- Tactical pause
- Pause and resume the game with a configurable keybind.
- Issue orders while the simulation is paused; queued orders execute when play
  resumes.
- Start or cancel unit training, upgrades, and research during tactical pause
  without advancing their progress.

 b |----- Keybinds
- Remap supported game commands, camera controls, and CmdPause shortcuts in the
  launcher. The launcher groups game commands by their original English letter
  and applies them through language-independent command IDs.

 c |----- Display and widescreen
- Expand the visible play area for widescreen displays while adapting the HUD
  and mouse alignment to the wider view.
- Keep the original game artwork sharp and place the minimap and command buttons
  at the outer edges of the HUD.

 d |----- Offline play and LAN
- Start StarCraft directly or use the Battle.net launcher route.
- CmdPause's tactical pause, widescreen, and 48-unit features block online access
  while enabled; local network destinations are not targeted.

 e |----- Select up to 48 units
- Select and command up to 48 units instead of the game's normal 12-unit limit.
- Use drag selection, double-click for same-type units, Ctrl-click, Shift-click,
  Shift-drag, and control groups to build or adjust a selection.
- Additional battlefield circles identify selected units beyond the 12 portraits
  displayed in the HUD. The expanded selection and orders also work during
  tactical pause.


--------------------------------------------------------------------------------
2. INSTALLATION INSTRUCTIONS
--------------------------------------------------------------------------------
Step 1: Extract the contents of this ZIP file into a folder of your choice.
        Keep the Widescreen folder beside the launcher.
Step 2: Close any running StarCraft session before replacing package files.
Step 3: Open “StarCraft - CmdPause.exe”. The game executable path appears above
        the keybind list. If needed, use the “...” button to select StarCraft.exe
        in your installation's x86_64 folder.
Step 4: Review the keybinds and options, then click “Save & Play”. The launcher
        saves the settings before starting the game.
Step 5: Keep CmdPause open while playing. Enter a supported single-player match
        or a LAN match against computer opponents.

Requirements:
- 64-bit Windows and .NET Framework 4.x.
- Your own installed copy of StarCraft 1.23.10.13515 (64-bit / x64). Other game
  builds are rejected by the compatibility check.
- Windows Firewall enabled and administrator access when any mod feature that
  blocks online access is enabled.
- The bundled Widescreen folder and runtime files must remain beside the launcher.


--------------------------------------------------------------------------------
3. OVERVIEW & HOW TO USE
--------------------------------------------------------------------------------
StarCraft - CmdPause is a launcher and gameplay utility for the supported 64-bit
StarCraft build. It provides configurable keybinds, tactical pause, widescreen
support, and expanded unit selection. It is intended for offline play, including
LAN matches against computer opponents.

A- LAUNCHER AND GAME SELECTION
------------------------------
- The launcher remembers the selected StarCraft.exe path and user settings.
- Use the “...” button beside the path to choose StarCraft.exe in the game's
  x86_64 folder on a different computer or installation.
- “Skip Battle.net” starts StarCraft.exe directly with the game's -launch
  argument. Uncheck it to use the normal Battle.net launcher route.
- Tactical pause, Widescreen, and Select up to 48 units start enabled by
  default. Their state is saved by the launcher. These options cannot be changed
  while StarCraft is running; close the game before changing them.
- When any of those three mod features is enabled, CmdPause blocks online access
  for the selected StarCraft.exe. Skip Battle.net only controls which launch
  route is used; it does not enable or disable the other features.
- Keep the launcher open while StarCraft is running so its gameplay support
  remains active.

B- KEYBINDS
-----------
- Tactical Pause is listed first, followed by Pan Up, Pan Down, Pan Left, and
  Pan Right. Space is the default pause key; the arrow keys are the default
  camera keys.
- To edit a keybind, left-click its cell and press the replacement key. Use
  “Clear” to remove a binding. If another action already uses that key, choose
  “Reassign” to move the key to this action.
- Search filters the list by action name or assigned key. “Save keybinds” saves
  edits; “Cancel” discards unsaved changes; “Restore defaults” resets the list.
- Closing the launcher with unsaved keybind changes offers Save, Discard, or
  Cancel. Keybinds can be saved while StarCraft is running.
- Game-command keybinds use language-independent command IDs. English, French,
  and German have been play-tested; other languages use the same IDs but have
  not been verified.
- The launcher applies supported game commands through 234 command IDs. The
  launcher groups commands by their original English letter; changing a group
  changes all commands assigned to that key. Game commands accept letter keys.
  Pause and camera controls support their available non-letter keys as well.
- Pan shortcuts pass keys through in game menus and text fields, so remapped
  camera letters remain available for character names, save names, and other
  text entry. The launcher suspends its key handling while game dialogs are open.

C- TACTICAL PAUSE AND MENUS
---------------------------
- Press the Tactical Pause key to hold the simulation. Select units and issue
  movement, attack, patrol, stop, hold-position, and other supported orders.
  Queued orders execute when play resumes.
- Press the same key again to resume. Unit training, upgrades, and research can
  be started or cancelled during pause; their progress remains frozen until play
  resumes.
- A click-through “Paused” label appears below the population counter only
  during gameplay while CmdPause owns the pause and StarCraft is focused. It
  hides in menus and when the game leaves gameplay.
- The pause shortcut does not open or pause menus. Close the F10 game menu before
  using the tactical-pause shortcut.
- If StarCraft clears its scheduler hold, CmdPause ends the pause and reports the
  status in the launcher instead of showing an error dialog.

D- WIDESCREEN DISPLAY
---------------------
- Check “Widescreen” below the game path and click “Save & Play”. The setting is
  remembered. It is independent of “Skip Battle.net”.
- Menus and gameplay adapt automatically to the wider view. The minimap remains
  on the left, command buttons on the right, and the added HUD area uses sharp
  metal filler while retaining the original panel proportions.
- Mouse alignment is adjusted for battlefield clicks, HUD buttons, menus,
  tooltips, and cursor feedback. Results depend on the supported game build and
  display mode.
- Widescreen does not change Windows or game resolution. Changes apply when the
  game starts; close StarCraft before switching modes.
- If using the Battle.net route, click Play there within five minutes for the
  widescreen support to attach automatically.
- Exclusive fullscreen may hide external overlays. Use windowed or borderless
  mode if overlays are needed.

E- SELECTING UP TO 48 UNITS
---------------------------
- Check “Select up to 48 units” below the game path. Expanded selection is
  available in supported single-player and LAN-versus-computer matches.
- Use drag selection, double-click to select the same unit type, Ctrl-click,
  Shift-click, and Shift-drag to build or adjust the selection.
- Control groups can save, add, and recall up to 48 units, including surviving
  units after losses. Orders apply to the full selection, including during
  tactical pause.
- Additional battlefield circles identify selected units beyond the game's
  normal 12 portraits. The HUD portrait area itself continues to display up to
  12 units.

F- OFFLINE PLAY AND LAN
-----------------------
- Tactical pause, Widescreen, and Select up to 48 units are intended for offline
  modded play. When enabled, CmdPause creates a temporary Windows Firewall rule
  for the selected StarCraft.exe that blocks Internet destinations; local
  network destinations are not targeted.
- Windows Firewall must be enabled and administrator access is required. The
  launcher will not start the mod features if it cannot establish the rule.
  Battle.net login buttons may remain visible even though online access is
  blocked.
- To return to standard online play, close StarCraft, turn off all three mod
  features, then use “Save & Play”. Existing game sessions remain blocked until
  restart because game modifications may remain active.
- The offline helper removes its own rule after the launcher closes and the game
  exits, or after all three features are disabled with no game running. Restarting
  Windows also clears the temporary rule. Existing firewall rules are not changed.
- LAN matches against computer opponents have been tested with the listed mod
  features. Tactical pause is not synchronized between human LAN players; play
  with other human players is not supported.
- For LAN-versus-computer play, all players on the local computer can use the
  mod. The launcher suspends its key handling in LAN dialogs so remapped camera
  letters can be typed in save names.


--------------------------------------------------------------------------------
4. COMPATIBILITY & TROUBLESHOOTING
--------------------------------------------------------------------------------
Supported build:
- StarCraft 1.23.10.13515, 64-bit / x64. Other game builds are rejected by the
  compatibility check and are not supported.

Requirements and notes:
- Keep the launcher open while playing. Close StarCraft before replacing package
  files or changing options that are locked during a game session.
- Keep the Widescreen folder beside the launcher and extract the package into a
  folder where it can write session diagnostic logs.
- The launcher does not change the game's display resolution.
- The pause key does not activate in menus. Close F10 before using tactical pause.
- If an update changes the game's executable or frame scheduler, some features
  may become unavailable until compatibility is updated.
- If online access is blocked, close StarCraft and disable Tactical pause,
  Widescreen, and Select up to 48 units before launching the game again.

Removal:
Close StarCraft and the launcher, then delete the extracted CmdPause folder.
CmdPause removes its temporary firewall rule after the game and launcher exit.
User settings are stored under %LOCALAPPDATA%\BroodWarTacticalPause.


--------------------------------------------------------------------------------
5. CREDITS, RIGHTS & DISCLAIMER
--------------------------------------------------------------------------------
Mod author: Sloul Des Tucs

Sloul Des Tucs designed the tactical-pause workflow and playtested StarCraft -
CmdPause. OpenAI Codex assisted with implementation and the launcher interface.
The Battlecruiser schematic is drawn by the launcher using lines and shapes.

StarCraft, Brood War, the Battlecruiser design, and the game's original assets
are the property of their respective rights holders. StarCraft - CmdPause is an
independent fan project and is not affiliated with or endorsed by Blizzard
Entertainment.

This modification is provided “AS IS”, without warranty of any kind. Use it at
your own risk. The author is not responsible for lost data, damaged files, or
other issues resulting from use. Keep backups of custom game settings.


--------------------------------------------------------------------------------
6. Licenses
--------------------------------------------------------------------------------
Third-party license notices for the bundled Python runtime and related components
are provided in the “Widescreen” folder, including runtime\LICENSE.txt and
Keystone-LICENSE.txt. Those notices apply to their respective components.
StarCraft and Brood War remain the property of their rights holders.
