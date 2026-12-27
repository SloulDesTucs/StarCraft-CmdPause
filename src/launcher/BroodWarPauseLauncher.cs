using System;
using System.Diagnostics;
using System.IO;
using System.Collections.Generic;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Windows.Forms;

[assembly: System.Reflection.AssemblyTitle("StarCraft - CmdPause")]
[assembly: System.Reflection.AssemblyProduct("StarCraft - CmdPause")]
[assembly: System.Reflection.AssemblyDescription("StarCraft - CmdPause")]
[assembly: System.Reflection.AssemblyCompany("Sloul Des Tucs")]

internal sealed class Launcher : Form
{
    private const string ModName = "StarCraft - CmdPause";
    private const int DeadlineOffset = 0x1067D08;
    private const int HoldOffset = 0x1067D0C;
    private const int MenuOffset = 0xE7FA7C;
    // 1.23.10.13515: state 3 dispatches the match simulation at RVA 0x306F90.
    // Confirmed by the dispatcher at 0x2F0DA5 and state comparison at 0x350D20.
    private const int GameStateOffset = 0x106D748;
    private static readonly byte[] GameStateSignature = {0x39,0x0D,0x22,0xCA,0xD1,0x00,0x0F,0x94,0xC0,0xC3};
    private const int HoldMilliseconds = 3000;
    private static readonly byte[] Signature = {
        0x8B, 0x05, 0xBD, 0x0C, 0xD6, 0x00, 0x8B, 0x4C, 0x24,
        0x24, 0x2B, 0xC8, 0x8B, 0xC1, 0x85, 0xC0, 0x7C, 0x1F
    };

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
    [DllImport("kernel32.dll")]
    private static extern bool CloseHandle(IntPtr handle);
    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool ReadProcessMemory(IntPtr handle, IntPtr address, byte[] bytes,
        UIntPtr length, out UIntPtr transferred);
    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool WriteProcessMemory(IntPtr handle, IntPtr address, byte[] bytes,
        UIntPtr length, out UIntPtr transferred);
    [DllImport("user32.dll")]
    private static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")]
    private static extern uint GetWindowThreadProcessId(IntPtr window, out uint pid);
    [DllImport("user32.dll")]
    private static extern IntPtr SetWindowsHookEx(int id, KeyboardHook callback, IntPtr module, uint thread);
    [DllImport("user32.dll")]
    private static extern bool UnhookWindowsHookEx(IntPtr hook);
    [DllImport("user32.dll")]
    private static extern IntPtr CallNextHookEx(IntPtr hook, int code, IntPtr message, IntPtr data);
    [DllImport("kernel32.dll", CharSet = CharSet.Auto)]
    private static extern IntPtr GetModuleHandle(string name);
    private delegate IntPtr KeyboardHook(int code, IntPtr message, IntPtr data);
    private KeyboardHook keyboardCallback;
    private IntPtr keyboardHook;
    [DllImport("user32.dll")]
    private static extern void keybd_event(byte key, byte scan, uint flags, UIntPtr extra);
    private readonly Dictionary<int, int> heldKeys = new Dictionary<int, int>();
    private readonly Dictionary<int, int> bindings = new Dictionary<int, int>();
    private readonly List<int> gameKeys = new List<int>();
    private bool chatTextEntry;
    private bool enterKeyDown;
    private readonly DataGridView hotkeys = new DataGridView();
    private readonly string settingsPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "BroodWarTacticalPause", "hotkeys.txt");

    private IntPtr OnKeyboard(int code, IntPtr message, IntPtr data)
    {
        if (code < 0 || (Marshal.ReadInt32(data, 8) & 0x10) != 0)
            return CallNextHookEx(keyboardHook, code, message, data);
        int key = Marshal.ReadInt32(data);
        int kind = message.ToInt32();
        bool down = kind == 0x100 || kind == 0x104;
        bool up = kind == 0x101 || kind == 0x105;
        uint foreground;
        GetWindowThreadProcessId(GetForegroundWindow(), out foreground);
        bool gameFocused = game != null && !game.HasExited && foreground == (uint)game.Id;
        if (!gameFocused) { chatTextEntry = false; enterKeyDown = false; }

        // LAN menus do not set MenuOffset. The native dialog-depth byte is
        // 0 in gameplay, 1 in F10, and 2 in its Save Game dialog.
        if (gameFocused) {
            bool dialogOpen;
            try { dialogOpen = (ReadUInt(0x106FE28) & 0xFFu) != 0; }
            catch { return CallNextHookEx(keyboardHook, code, message, data); }
            if (dialogOpen) {
                ReleaseKeys();
                chatTextEntry = false;
                enterKeyDown = false;
                return CallNextHookEx(keyboardHook, code, message, data);
            }
        }

        // Enter toggles StarCraft's multiplayer chat input. While typing, do
        // not turn remapped camera keys into arrows; Escape cancels the text.
        if (key == 13 && up) {
            enterKeyDown = false;
            return CallNextHookEx(keyboardHook, code, message, data);
        }
        if (key == 13 && down && gameFocused) {
            bool matchScreen = false;
            try { matchScreen = IsGameplayScreen(ReadUInt(GameStateOffset), ReadUInt(MenuOffset)); }
            catch { }
            if (matchScreen && !enterKeyDown) chatTextEntry = !chatTextEntry;
            enterKeyDown = true;
            return CallNextHookEx(keyboardHook, code, message, data);
        }
        if (chatTextEntry && gameFocused) {
            if (down && key == 27) chatTextEntry = false;
            return CallNextHookEx(keyboardHook, code, message, data);
        }
        int target;
        if (heldKeys.TryGetValue(key, out target)) {
            if (up) {
                heldKeys.Remove(key);
                if (target >= 0) SendGameKey(target, true);
            }
            return new IntPtr(1);
        }
        if (down && gameFocused && bindings.TryGetValue(key, out target)) {
            // Keep every remap scoped to an active match. This lets the
            // original keys, including Escape, navigate main-menu screens.
            bool inGameplay;
            try { inGameplay = IsGameplayScreen(ReadUInt(GameStateOffset), ReadUInt(MenuOffset)); }
            catch { return CallNextHookEx(keyboardHook, code, message, data); }
            if (!inGameplay) return CallNextHookEx(keyboardHook, code, message, data);
            if (target == -1 && !tacticalPause.Checked) return CallNextHookEx(keyboardHook, code, message, data);
            heldKeys.Add(key, target);
            if (target == -1) BeginInvoke((Action)delegate { Run(delegate {
                if (game == null || game.HasExited) return;
                if (ownsHold) Resume();
                else if (ReadUInt(GameStateOffset) == 3 && ReadUInt(MenuOffset) == 0) Pause();
            }); });
            else if (target >= 0) SendGameKey(target, false);
            return new IntPtr(1);
        }
        return CallNextHookEx(keyboardHook, code, message, data);
    }

    private static void SendGameKey(int key, bool up)
    {
        bool extended = key >= 33 && key <= 46;
        keybd_event((byte)key, 0, (up ? 2u : 0u) | (extended ? 1u : 0u), UIntPtr.Zero);
    }

    private void ReleaseKeys()
    {
        foreach (int target in heldKeys.Values) if (target >= 0) SendGameKey(target, true);
        heldKeys.Clear();
    }

    private string KeyName(int key) { return key == 0 ? "Unassigned" : ((Keys)key).ToString(); }

    private string ActionName(int key)
    {
        switch (key) {
            case -1: return "Tactical Pause";
            case 38: return "Pan Up";
            case 40: return "Pan Down";
            case 37: return "Pan Left";
            case 39: return "Pan Right";
            case 65: return "Attack / Heal / Arbiter / Academy / Armory / Assimilator / Arbiter Tribunal / Infantry Armor / Ground Armor / Air Armor / Flyer Attacks / Missile Attacks / Apollo Reactor / Apial Sensors / Antennae / Adrenal Glands / Anabolic Synthesis";
            case 66: return "Build Basic Structure / Basic Mutation / Barracks / Battlecruiser / Shield Battery / Robotics Support Bay / Spawn Broodling / Research Burrow";
            case 67: return "Return Cargo / Cloak / Decloak / Consume / Mind Control / Medic / Carrier / Command Center / Comsat Station / Control Tower / Machine Shop / Covert Ops / Photon Cannon / Citadel of Adun / Creep Colony / Carapace / Flyer Carapace / Chitinous Plating / Charon Boosters / Colossus Reactor / Carrier Capacity / Reaver Capacity";
            case 68: return "Defensive Matrix / Disruption Web / Dropship / Dragoon / Drone / Devourer Aspect / Hydralisk Den / Defiler Mound / Caduceus Reactor";
            case 69: return "EMP Shockwave / Ensnare / Maelstrom / Engineering Bay / Extractor";
            case 70: return "Optical Flare / Feedback / Firebat / Defiler / Factory / Forge / Fleet Beacon";
            case 71: return "Gather / Plague / Ghost / Goliath / Guardian Aspect / Gateway / Greater Spire / Grooved Spines / Gamete Meiosis / Gravitic Drive / Gravitic Thrusters / Gravitic Booster";
            case 72: return "Hold Position / Hydralisk / Hatchery / Hive / Ship Plating / Research Hallucination";
            case 73: return "Use Spider Mines / Irradiate / Infest Command Center / Interceptor / Infested Terran / Science Facility / Ion Thrusters";
            case 74: return "Argus Jewel";
            case 75: return "Dark Templar / Khaydarin Amulet / Khaydarin Core";
            case 76: return "Load / Lift / Land / Lockdown / Hallucination / Lurker Aspect / Lair / Leg Enhancements";
            case 77: return "Move / Marine / Mutalisk / Research Spider Mines / Research Mind Control / Metabolic Boost / Muscular Augments / Metasynaptic Node / Moebius Reactor / Melee Attacks";
            case 78: return "Nuclear Strike / Arm Nuclear Silo / Nuclear Silo / Nexus / Nydus Canal / Nydus Exit";
            case 79: return "Siege Mode / Tank Mode / Observer / Corsair / Overlord / Observatory / Ocular Implants";
            case 80: return "Patrol / Probe / Pylon / Physics Lab / Vehicle Plating / Research Psionic Storm / Pneumatized Carapace";
            case 81: return "Queen / Queen's Nest";
            case 82: return "Repair / Rally Point / Restoration / Parasite / Recall / Recharge Shields / Archon Merge / Dark Archon Merge / Scarab / Refinery / Robotics Facility";
            case 83: return "Stop / Scanner Sweep / Select Larva / SCV / Shuttle / Scout / Scourge / Supply Depot / Starport / Stargate / Spawning Pool / Spire / Spore Colony / Ship Weapons / Plasma Shields / Siege Tech / Research Stasis Field / Research Plague / Singularity Charge / Scarab Damage / Sensor Array";
            case 84: return "Stim Packs / Psionic Storm / Stasis Field / Siege Tank / High Templar / Missile Turret / Templar Archives / Titan Reactor / Argus Talisman";
            case 85: return "Unload All / Burrow / Unburrow / Ultralisk / Bunker / Ultralisk Cavern / Sunken Colony / U-238 Shells";
            case 86: return "Advanced Structures / Advanced Mutation / Vulture / Science Vessel / Reaver / Evolution Chamber / Ventral Sacs";
            case 87: return "Dark Swarm / Wraith / Infantry Weapons / Vehicle Weapons / Ground Weapons / Air Weapons";
            case 89: return "Yamato Cannon / Valkyrie / Cybernetics Core";
            case 90: return "Zealot / Zergling";
            case 32: return "Go to last alert";
            case 9: return "Toggle minimap terrain / Cycle menu fields";
            case 13: return "Open chat";
            case 27: return "Cancel";
            case 113: return "Go to saved location 1 (F2)";
            case 114: return "Go to saved location 2 (F3)";
            case 115: return "Go to saved location 3 (F4)";
            case 116: return "Toggle remastered graphics (F5)";
            case 121: return "Game menu (F10)";
            case 122: return "Help and tips (F11)";
            case 187: return "Increase game speed / Multiplayer chat log";
            case 189: return "Decrease game speed";
            default:
                if (key >= 48 && key <= 57) return "Select control group " + (key - 48);
                return "Game key " + KeyName(key);
        }
    }

    private void SetupHotkeys()
    {
        gameKeys.Add(-1);
        gameKeys.AddRange(new int[] {38, 40, 37, 39});
        for (int k = 65; k <= 90; k++) gameKeys.Add(k);
        for (int k = 48; k <= 57; k++) gameKeys.Add(k);
        for (int k = 112; k <= 123; k++) gameKeys.Add(k);
        gameKeys.AddRange(new int[] {32, 9, 13, 27, 8, 33, 34, 35, 36, 45, 46, 186, 187, 188, 189, 190, 191, 192, 219, 220, 221, 222});
        hotkeys.SetBounds(16, 192, 648, 330);
        hotkeys.AllowUserToAddRows = false;
        hotkeys.AllowUserToDeleteRows = false;
        hotkeys.ShowCellToolTips = false;
        hotkeys.RowHeadersVisible = false;
        hotkeys.Columns.Add(new DataGridViewTextBoxColumn { Name = "Action", HeaderText = "Action / game key", ReadOnly = true, Width = 340 });
        var choices = new List<string>();
        choices.Add("Unassigned");
        foreach (int k in gameKeys) if (k >= 0) choices.Add(KeyName(k));
        hotkeys.Columns.Add(new DataGridViewButtonColumn { Name = "Binding", HeaderText = "Keybinds", Width = 220, FlatStyle = FlatStyle.Flat });
        hotkeys.Columns.Add(new DataGridViewButtonColumn { Name = "Clear", HeaderText = "", Text = "Clear", UseColumnTextForButtonValue = true, Width = 80, FlatStyle = FlatStyle.Flat });
        hotkeys.CellPainting += delegate(object sender, DataGridViewCellPaintingEventArgs e) {
            if(e.RowIndex<0 || (e.ColumnIndex!=1 && e.ColumnIndex!=2)) return;
            e.PaintBackground(e.ClipBounds,true);
            bool pause=e.RowIndex==0;
            bool disabled=pause && !tacticalPause.Checked;
            var bounds=new Rectangle(e.CellBounds.X+7,e.CellBounds.Y+4,e.CellBounds.Width-14,e.CellBounds.Height-8);
            Color fill=pause?Color.FromArgb(249,215,123):Color.FromArgb(0,226,229);
            if(disabled) fill=Color.FromArgb(42,48,59);
            using(var brush=new SolidBrush(fill)) e.Graphics.FillRectangle(brush,bounds);
            using(var pen=new Pen(pause?Color.FromArgb(235,176,54):Color.FromArgb(0,173,187))) e.Graphics.DrawRectangle(pen,bounds);
            TextRenderer.DrawText(e.Graphics,Convert.ToString(e.FormattedValue),hotkeys.Font,bounds,disabled?Color.FromArgb(135,141,151):Color.FromArgb(10,25,47),TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter|TextFormatFlags.EndEllipsis);
            e.Handled=true;
        };
        hotkeys.CellContentClick += delegate(object sender, DataGridViewCellEventArgs e) {
            if(e.RowIndex < 0 || (e.RowIndex == 0 && !tacticalPause.Checked)) return;
            if(e.ColumnIndex == 2) hotkeys.Rows[e.RowIndex].Cells[1].Value = "Unassigned";
            else if(e.ColumnIndex == 1) CaptureHotkey(e.RowIndex);
        };
        foreach (int k in gameKeys) {
            int row = hotkeys.Rows.Add(ActionName(k), KeyName(k == -1 ? 32 : k == 32 ? 0 : k));
        }
        if (File.Exists(settingsPath)) {
            try {
                foreach (string line in File.ReadAllLines(settingsPath)) {
                    string[] pair = line.Split('=');
                    int destination, input;
                    if (pair.Length != 2 || !int.TryParse(pair[0], out destination) || !int.TryParse(pair[1], out input)) throw new InvalidDataException("Invalid saved hotkeys.");
                    int row = gameKeys.IndexOf(destination);
                    if (row < 0 || !choices.Contains(KeyName(input))) throw new InvalidDataException("Unknown saved hotkey.");
                    hotkeys.Rows[row].Cells[1].Value = KeyName(input);
                }
                ApplyHotkeys(false);
            } catch (Exception error) {
                MessageBox.Show("Saved hotkeys could not be loaded: " + error.Message + " Defaults will be used.", ModName);
                ResetHotkeys(); ApplyHotkeys(false);
            }
        } else ApplyHotkeys(false);
        RememberSavedHotkeys();
        var save = new Button { Text = "Save keybinds", Left = 16, Top = 534, Width = 150 };
        saveHotkeysButton = save;
        save.Click += delegate { Run(delegate { ApplyHotkeys(true); }); };
        var reset = new Button { Text = "Restore defaults", Left = 180, Top = 534, Width = 150 };
        restoreDefaultsButton = reset;
        reset.Click += delegate { ResetHotkeys(); };
        Controls.AddRange(new Control[] {hotkeys, save, reset});
    }

    private void CaptureHotkey(int row)
    {
        if (row == 0 && !tacticalPause.Checked) return;
        using(var dialog = new Form()) {
            dialog.Text = ModName + " - Set hotkey";
            dialog.Font = Font;
            dialog.ClientSize = new Size(420, 175);
            dialog.FormBorderStyle = FormBorderStyle.FixedDialog;
            dialog.StartPosition = FormStartPosition.CenterParent;
            dialog.MaximizeBox = false;
            dialog.MinimizeBox = false;
            dialog.KeyPreview = true;
            var message = new Label {Text = "Press a new key for " + ActionName(gameKeys[row]) + ".", Left=20, Top=20, Width=380, Height=80};
            var cancel = new Button {Text="Cancel", Left=280, Top=125, Width=120, DialogResult=DialogResult.Cancel};
            int pendingKey=0;
            var reassign=new Button {Text="Reassign",Left=140,Top=125,Width=120,Visible=false};
            reassign.Click+=delegate {
                if(pendingKey==0) return;
                for(int i=0;i<hotkeys.Rows.Count;i++)
                    if(i!=row && Convert.ToString(hotkeys.Rows[i].Cells[1].Value)==KeyName(pendingKey))
                        hotkeys.Rows[i].Cells[1].Value="Unassigned";
                hotkeys.Rows[row].Cells[1].Value=KeyName(pendingKey);
                dialog.DialogResult=DialogResult.OK;
                dialog.Close();
            };
            dialog.Controls.AddRange(new Control[]{message,reassign,cancel});
            dialog.KeyDown += delegate(object sender, KeyEventArgs e) {
                e.Handled = true;
                e.SuppressKeyPress = true;
                pendingKey=0;
                reassign.Visible=false;
                int key=(int)e.KeyCode;
                if(e.Modifiers != Keys.None || !gameKeys.Contains(key) || key<0) {
                    message.Text="Press one supported key without Ctrl, Shift or Alt. Click Cancel to leave this unchanged.";
                    return;
                }
                for(int i=0;i<hotkeys.Rows.Count;i++) {
                    if(i != row && Convert.ToString(hotkeys.Rows[i].Cells[1].Value)==KeyName(key)) {
                        pendingKey=key;
                        reassign.Visible=true;
                        message.Text=KeyName(key)+" is assigned to "+ActionName(gameKeys[i])+". Click Reassign to clear that binding and use it for "+ActionName(gameKeys[row])+", or press a different key.";
                        return;
                    }
                }
                hotkeys.Rows[row].Cells[1].Value=KeyName(key);
                dialog.DialogResult=DialogResult.OK;
                dialog.Close();
            };
            dialog.ShowDialog(this);
        }
    }

    private string[] savedHotkeyValues;
    private Button cancelEdits;
    private Button saveHotkeysButton;
    private Button restoreDefaultsButton;

    private void UpdateHotkeyButtonStates()
    {
        if (cancelEdits == null) return;
        bool changed = HasUnsavedHotkeyChanges();
        bool differsFromDefaults = false;
        for (int i = 0; i < gameKeys.Count; i++) {
            int k = gameKeys[i];
            string defaultValue = KeyName(k == -1 ? 32 : k == 32 ? 0 : k);
            if (Convert.ToString(hotkeys.Rows[i].Cells[1].Value) != defaultValue) { differsFromDefaults = true; break; }
        }
        foreach (Button button in new Button[] {cancelEdits, saveHotkeysButton, restoreDefaultsButton}) {
            if (button == null) continue;
            bool enabled = button == restoreDefaultsButton ? differsFromDefaults : changed;
            button.Enabled = enabled;
            button.BackColor = enabled ? Color.FromArgb(43,63,107) : Color.FromArgb(42,48,59);
            button.ForeColor = enabled ? Color.FromArgb(241,245,252) : Color.FromArgb(135,141,151);
            button.FlatAppearance.BorderColor = enabled ? Color.FromArgb(64,86,132) : Color.FromArgb(65,71,81);
        }
    }

    private bool HasUnsavedHotkeyChanges()
    {
        if (savedHotkeyValues == null) return false;
        for (int i = 0; i < gameKeys.Count; i++)
            if (Convert.ToString(hotkeys.Rows[i].Cells[1].Value) != savedHotkeyValues[i]) return true;
        return false;
    }

    private DialogResult ConfirmUnsavedHotkeys()
    {
        using (var dialog = new Form()) {
            dialog.Text = ModName;
            dialog.Font = Font;
            dialog.ClientSize = new Size(490,155);
            dialog.FormBorderStyle = FormBorderStyle.FixedDialog;
            dialog.StartPosition = FormStartPosition.CenterParent;
            dialog.MinimizeBox = false;
            dialog.MaximizeBox = false;
            dialog.ShowInTaskbar = false;
            dialog.BackColor = Color.FromArgb(12,29,54);
            dialog.ForeColor = Color.FromArgb(241,245,252);
            dialog.Controls.Add(new Label {Text="You have unsaved hotkey changes.\nSave them before closing?",Left=24,Top=22,Width=442,Height=55});
            var save = new Button {Text="Save",Left=104,Top=100,Width=112,Height=34,DialogResult=DialogResult.Yes};
            var discard = new Button {Text="Discard",Left=228,Top=100,Width=112,Height=34,DialogResult=DialogResult.No};
            var cancel = new Button {Text="Cancel",Left=352,Top=100,Width=112,Height=34,DialogResult=DialogResult.Cancel};
            foreach (Button button in new Button[] {save,discard,cancel}) {
                button.FlatStyle=FlatStyle.Flat;
                button.BackColor=Color.FromArgb(43,63,107);
                button.ForeColor=dialog.ForeColor;
                dialog.Controls.Add(button);
            }
            dialog.CancelButton=cancel;
            dialog.AcceptButton=cancel;
            dialog.ActiveControl=cancel;
            return dialog.ShowDialog(this);
        }
    }

    private void RememberSavedHotkeys()
    {
        savedHotkeyValues = new string[gameKeys.Count];
        for (int i = 0; i < gameKeys.Count; i++)
            savedHotkeyValues[i] = Convert.ToString(hotkeys.Rows[i].Cells[1].Value);
        UpdateHotkeyButtonStates();
    }

    private void CancelHotkeyChanges()
    {
        hotkeys.CancelEdit();
        if (savedHotkeyValues == null) return;
        for (int i = 0; i < gameKeys.Count; i++)
            hotkeys.Rows[i].Cells[1].Value = savedHotkeyValues[i];
    }

    private void ResetHotkeys()
    {
        for (int i = 0; i < gameKeys.Count; i++) {
            int k = gameKeys[i];
            hotkeys.Rows[i].Cells[1].Value = KeyName(k == -1 ? 32 : k == 32 ? 0 : k);
        }
    }

    private void ApplyHotkeys(bool save)
    {
        hotkeys.EndEdit();
        var next = new Dictionary<int, int>();
        var lines = new List<string>();
        for (int i = 0; i < gameKeys.Count; i++) {
            string name = Convert.ToString(hotkeys.Rows[i].Cells[1].Value);
            int input = name == "Unassigned" ? 0 : (int)(Keys)Enum.Parse(typeof(Keys), name);
            if (input != 0) {
                if (next.ContainsKey(input)) throw new InvalidOperationException(KeyName(input) + " is assigned twice. Unassign its other row first.");
                next.Add(input, gameKeys[i]);
            }
            lines.Add(gameKeys[i] + "=" + input);
        }
        if (!next.ContainsValue(-1) && ownsHold) Resume();
        if (save) {
            Directory.CreateDirectory(Path.GetDirectoryName(settingsPath));
            string temp = settingsPath + ".tmp";
            File.WriteAllLines(temp, lines.ToArray());
            if (File.Exists(settingsPath)) File.Replace(temp, settingsPath, null);
            else File.Move(temp, settingsPath);
        }
        ReleaseKeys();
        bindings.Clear();
        foreach (var pair in next) if (pair.Key != pair.Value) bindings.Add(pair.Key, pair.Value);
        foreach (int key in gameKeys) if (key >= 0 && !next.ContainsKey(key)) bindings[key] = -2;
        if (save) RememberSavedHotkeys();
        if (save) status.Text = "Hotkeys saved. They apply while the launcher is enabled and StarCraft is focused.";
    }

    private readonly CheckBox tacticalPause = new CheckBox { Checked = true };
    private readonly string tacticalPausePreference = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "BroodWarTacticalPause", "tactical-pause.txt");
    private readonly CheckBox largeSelection = new CheckBox();
    private readonly string selectionPreference = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "BroodWarTacticalPause", "selection48.txt");
    private Process trainingSession;
    private string trainingStopFile;
    private int trainingAttemptPid;
    private DateTime nextTrainingCheck = DateTime.MinValue;
    private Process selectionSession;
    private string selectionStopFile;
    private int selectionAttemptPid;
    private DateTime nextSelectionCheck = DateTime.MinValue;
    private readonly CheckBox widescreen = new CheckBox();
    private Process widescreenSession;
    private readonly string widescreenPreference = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "BroodWarTacticalPause", "widescreen.txt");
    private bool WidescreenRunning { get { return widescreenSession != null && !widescreenSession.HasExited; } }
    private readonly CheckBox directLaunch = new CheckBox();
    private readonly string launchPreference = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "BroodWarTacticalPause", "direct-launch.txt");
    private string lastReportedError;
    private readonly Label status = new Label();
    private readonly Button attach = new Button();
    private readonly Label solo = new Label();
    private bool autoEnable = true;
    private readonly Stopwatch discoveryClock = Stopwatch.StartNew();
    private long nextDiscovery;
    private readonly Timer timer = new Timer();
    private DateTime nextOptionLockCheck = DateTime.MinValue;
    private bool gameOptionsLocked;
    private readonly Stopwatch elapsed = new Stopwatch();
    private IntPtr handle, imageBase;
    private Process game;
    private bool ownsHold;
    private uint startDeadline;
    private uint? heldDeadline;
    private long nextRenewal;

    private static readonly Stopwatch startupClock = Stopwatch.StartNew();
    private static void StartupTrace(string stage)
    {
        try {
            string folder=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"BroodWarTacticalPause");
            Directory.CreateDirectory(folder);
            File.AppendAllText(Path.Combine(folder,"startup.log"),DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss.fff")+" | "+startupClock.ElapsedMilliseconds+" ms | "+stage+Environment.NewLine);
        } catch { }
    }

    [STAThread]
    private static void Main()
    {
        StartupTrace("Main entered; process started " + Process.GetCurrentProcess().StartTime.ToString("HH:mm:ss.fff"));
        bool first;
        using (var instance = new System.Threading.Mutex(true, "BroodWarTacticalPauseLauncher", out first))
        {
            if (!first) { MessageBox.Show(ModName + " is already open.", ModName); return; }
            Application.EnableVisualStyles();
            StartupTrace("Visual styles ready");
            var window=new Launcher();
            StartupTrace("Window constructed");
            Application.Run(window);
        }
    }

    private Launcher()
    {
        Text = ModName;
        ClientSize = new System.Drawing.Size(680, 625);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        var launch = new Button { Text = "Launch StarCraft", Left = 16, Top = 14, Width = 175 };
        launch.Click += delegate { Run(delegate { ApplyHotkeys(true); LaunchGame(); }); };
        attach.Text = "Disable keybinds";
        attach.SetBounds(205, 14, 175, 26);
        attach.Click += delegate { Run(delegate {
            if (autoEnable) {
                Detach();
                autoEnable = false;
                attach.Text = "Enable keybinds";
                status.Text = "Tactical pause disabled.";
            } else {
                autoEnable = true;
                nextDiscovery = 0;
                attach.Text = "Disable keybinds";
                status.Text = "Waiting for StarCraft. Hotkeys will enable automatically.";
            }
        }); };
        solo.Text = "Single-player and LAN vs computer opponents. Hotkeys enable automatically.";
        solo.SetBounds(16, 52, 420, 25);
        status.SetBounds(16, 87, 438, 75);
        status.Text = "Waiting for StarCraft. Enter a single-player or LAN-vs-computer match.";
        Controls.AddRange(new Control[] { launch, attach, solo, status });
        var hint = new Label { Text = "Shared game keys affect all commands using that key. Modifiers (Shift/Ctrl/Alt) stay unchanged.", Left = 16, Top = 160, Width = 648, Height = 32 };
        Controls.Add(hint);
        StartupTrace("Loading hotkeys");
        SetupHotkeys();
        StartupTrace("Hotkeys loaded");
        directLaunch.Text = "Launch directly (skip Battle.net)";
        directLaunch.SetBounds(16, 580, 600, 25);
        directLaunch.Checked = ReadOptionPreference(launchPreference, true);
        directLaunch.CheckedChanged += delegate { Run(delegate {
            Directory.CreateDirectory(Path.GetDirectoryName(launchPreference));
            File.WriteAllText(launchPreference, directLaunch.Checked ? "1" : "0");
        }); };
        Controls.Add(directLaunch);
        widescreen.Text = "Widescreen";
        widescreen.AutoSize = true;
        widescreen.Margin = new Padding(24,2,0,0);
        widescreen.Checked = ReadOptionPreference(widescreenPreference, true);
        widescreen.CheckedChanged += delegate { Run(delegate {
            Directory.CreateDirectory(Path.GetDirectoryName(widescreenPreference));
            File.WriteAllText(widescreenPreference, widescreen.Checked ? "1" : "0");
            }); };
        largeSelection.Text = "Select up to 48 units";
        largeSelection.AutoSize = true;
        largeSelection.Margin = new Padding(24,2,0,0);
        largeSelection.Checked = ReadOptionPreference(selectionPreference, true);
        largeSelection.CheckedChanged += delegate { Run(delegate {
            Directory.CreateDirectory(Path.GetDirectoryName(selectionPreference));
            File.WriteAllText(selectionPreference, largeSelection.Checked ? "1" : "0");
            selectionAttemptPid = 0;
            nextSelectionCheck = DateTime.MinValue;
            if (!largeSelection.Checked) StopLargeSelection();
        }); };
        tacticalPause.Text = "Tactical pause";
        tacticalPause.AutoSize = true;
        tacticalPause.Margin = new Padding(14,2,0,0);
        tacticalPause.Checked = ReadOptionPreference(tacticalPausePreference, true);
        tacticalPause.CheckedChanged += delegate { Run(delegate {
            Directory.CreateDirectory(Path.GetDirectoryName(tacticalPausePreference));
            File.WriteAllText(tacticalPausePreference, tacticalPause.Checked ? "1" : "0");
            if (!tacticalPause.Checked && ownsHold) Resume();
            trainingAttemptPid = 0;
            nextTrainingCheck = DateTime.MinValue;
            if (!tacticalPause.Checked) StopTraining();
            if (hotkeys.Rows.Count > 0) {
                hotkeys.Rows[0].DefaultCellStyle.ForeColor = tacticalPause.Checked ? ForeColor : Color.FromArgb(135,141,151);
                hotkeys.InvalidateRow(0);
            }
        }); };
        StartupTrace("Building interface");
        BuildInterface(launch, hint);
        StartupTrace("Interface built");
        timer.Interval = 15;
        timer.Tick += delegate { Run(Poll); };
        Shown += delegate {
            StartupTrace("Window shown");
            BeginInvoke((Action)delegate { StartupTrace("First UI callback; enabling game detection"); timer.Start(); });
            keyboardCallback = OnKeyboard;
            keyboardHook = SetWindowsHookEx(13, keyboardCallback, GetModuleHandle(null), 0);
            if (keyboardHook == IntPtr.Zero) { attach.Enabled = false; status.Text = "Could not enable keyboard input: " + Marshal.GetLastWin32Error(); }
        };
        FormClosed += delegate { pauseIndicator.Dispose(); if (keyboardHook != IntPtr.Zero) UnhookWindowsHookEx(keyboardHook); };
        FormClosing += delegate(object sender, FormClosingEventArgs e) {
            if (HasUnsavedHotkeyChanges()) {
                DialogResult choice = ConfirmUnsavedHotkeys();
                if (choice != DialogResult.Yes && choice != DialogResult.No) { e.Cancel = true; return; }
                if (choice == DialogResult.Yes) {
                    try { ApplyHotkeys(true); }
                    catch (Exception error) {
                        e.Cancel = true;
                        MessageBox.Show(this, "Hotkeys could not be saved. The launcher will stay open.\n\n" + error.Message, ModName, MessageBoxButtons.OK, MessageBoxIcon.Warning);
                        return;
                    }
                }
            }
            try { StopTraining(); StopLargeSelection(); Detach(); } catch (Exception error) { status.Text = error.Message; e.Cancel = true; }
        };
    }

    private static bool ReadOptionPreference(string path, bool defaultValue)
    {
        try {
            if (!File.Exists(path)) return defaultValue;
            string value = File.ReadAllText(path).Trim();
            if (value == "1") return true;
            if (value == "0") return false;
        } catch { }
        return defaultValue;
    }

    private readonly TextBox executablePath = new TextBox();
    private readonly string executablePreference = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "BroodWarTacticalPause", "game-path.txt");

    private static void ValidateExecutable(string path)
    {
        if (!File.Exists(path) || !string.Equals(Path.GetFileName(path), "StarCraft.exe", StringComparison.OrdinalIgnoreCase))
            throw new InvalidOperationException("Choose StarCraft.exe from your game's x86_64 folder.");
        using(var file = new BinaryReader(File.OpenRead(path))) {
            if(file.ReadUInt16()!=0x5A4D) throw new InvalidOperationException("This is not a Windows game executable.");
            file.BaseStream.Position=0x3C;
            int offset=file.ReadInt32();
            if(offset<0 || offset>file.BaseStream.Length-6) throw new InvalidOperationException("Invalid executable header.");
            file.BaseStream.Position=offset;
            if(file.ReadUInt32()!=0x4550 || file.ReadUInt16()!=0x8664) throw new InvalidOperationException("Select the 64-bit StarCraft.exe inside x86_64.");
        }
    }

    private void BrowseExecutable()
    {
        using(var dialog=new OpenFileDialog()) {
            dialog.Title=ModName + " - Select StarCraft.exe in the x86_64 folder";
            dialog.Filter="StarCraft game (StarCraft.exe)|StarCraft.exe";
            dialog.CheckFileExists=true;
            if(File.Exists(executablePath.Text)) dialog.InitialDirectory=Path.GetDirectoryName(executablePath.Text);
            if(dialog.ShowDialog(this)!=DialogResult.OK) return;
            ValidateExecutable(dialog.FileName);
            Directory.CreateDirectory(Path.GetDirectoryName(executablePreference));
            File.WriteAllText(executablePreference, dialog.FileName);
            executablePath.Text=dialog.FileName;
            status.Text="Game location saved. Ready to launch.";
        }
    }

    private void BuildInterface(Button launch, Label hint)
    {
        Button save=null, reset=null;
        foreach(Control control in Controls) {
            if(control.Text=="Save keybinds") save=control as Button;
            if(control.Text=="Restore defaults") reset=control as Button;
        }
        SuspendLayout();
        Controls.Clear();
        Font=new Font("Segoe UI",10);
        BackColor=Color.FromArgb(20,37,77);
        ForeColor=Color.FromArgb(236,244,255);
        AutoScaleMode=AutoScaleMode.Dpi;
        FormBorderStyle=FormBorderStyle.Sizable;
        MaximizeBox=true;
        ClientSize=new Size(1200,800);
        MinimumSize=new Size(940,720);
        StartPosition=FormStartPosition.CenterScreen;
        var layout=new TableLayoutPanel {Dock=DockStyle.Fill,Padding=new Padding(24,16,24,16),ColumnCount=1,RowCount=8};
        foreach(float height in new float[]{120,112,0,0,0}) layout.RowStyles.Add(new RowStyle(SizeType.Absolute,height));
        layout.RowStyles.Add(new RowStyle(SizeType.Percent,100));
        layout.RowStyles.Add(new RowStyle(SizeType.Absolute,0));
        layout.RowStyles.Add(new RowStyle(SizeType.Absolute,26));
        var heading=new TableLayoutPanel {Dock=DockStyle.Fill,ColumnCount=1,RowCount=2,Margin=Padding.Empty};
        heading.RowStyles.Add(new RowStyle(SizeType.Absolute,43));
        heading.RowStyles.Add(new RowStyle(SizeType.Percent,100));
        heading.Controls.Add(new Label {Text="StarCraft",ForeColor=Color.FromArgb(246,249,255),Font=new Font("Segoe UI",22,FontStyle.Bold),Dock=DockStyle.Fill,Margin=Padding.Empty},0,0);
        heading.Controls.Add(new Label {Text="CmdPause",Font=new Font("Segoe UI",18,FontStyle.Bold),ForeColor=Color.FromArgb(235,176,54),Dock=DockStyle.Fill,Margin=Padding.Empty},0,1);
        var header=new TableLayoutPanel {Dock=DockStyle.Fill,ColumnCount=3,RowCount=1,Margin=new Padding(0,0,0,12),Padding=new Padding(24,16,24,0),BackColor=Color.FromArgb(10,25,47)};
        header.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        header.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,300));
        header.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,100));
        header.Controls.Add(heading,0,0);
        var about=new Button {Text="About",Size=new Size(90,34),Anchor=AnchorStyles.Top|AnchorStyles.Right,Margin=new Padding(0,8,0,0),FlatStyle=FlatStyle.Flat,BackColor=Color.FromArgb(22,43,79),Cursor=Cursors.Hand};
        about.FlatAppearance.BorderColor=Color.FromArgb(157,76,132);
        about.Click+=delegate {ShowAbout();};
        header.Controls.Add(new BattlecruiserSchematic {Dock=DockStyle.Fill,Margin=new Padding(4,0,12,8)},1,0);
        header.Controls.Add(about,2,0);
        layout.Controls.Add(header,0,0);
        var location=new TableLayoutPanel {Dock=DockStyle.Fill,ColumnCount=2,RowCount=3,Margin=Padding.Empty};
        location.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        location.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,44));
        location.RowStyles.Add(new RowStyle(SizeType.Absolute,27));
        location.RowStyles.Add(new RowStyle(SizeType.Absolute,40));
        location.RowStyles.Add(new RowStyle(SizeType.Absolute,32));
        location.Controls.Add(new Label {Text="STARCRAFT EXECUTABLE",Font=new Font("Segoe UI",9,FontStyle.Bold),ForeColor=Color.FromArgb(103,185,224),Dock=DockStyle.Fill},0,0);
        executablePath.ReadOnly=true;
        executablePath.Dock=DockStyle.Fill;
        executablePath.Margin=Padding.Empty;
        executablePath.BorderStyle=BorderStyle.None;
        executablePath.BackColor=Color.FromArgb(22,43,79);
        executablePath.ForeColor=Color.FromArgb(236,244,255);
        string defaultPath=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),"StarCraft","x86_64","StarCraft.exe");
        executablePath.Text=File.Exists(executablePreference) ? File.ReadAllText(executablePreference).Trim() : File.Exists(defaultPath) ? defaultPath : "";
        var browse=new Button {Text="...",AccessibleName="Browse for StarCraft executable",Dock=DockStyle.Fill,Margin=Padding.Empty};
        browse.Click+=delegate {Run(BrowseExecutable);};
        var pathBox=new TableLayoutPanel {Dock=DockStyle.Fill,ColumnCount=2,RowCount=1,Margin=new Padding(0,0,0,6),BackColor=Color.FromArgb(22,43,79),Padding=new Padding(1)};
        pathBox.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        pathBox.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,46));
        pathBox.RowStyles.Add(new RowStyle(SizeType.Percent,100));
        var pathInset=new Panel {Dock=DockStyle.Fill,Padding=new Padding(8,6,4,0),Margin=Padding.Empty};
        pathInset.Controls.Add(executablePath);
        pathBox.Controls.Add(pathInset,0,0);
        pathBox.Controls.Add(browse,1,0);
        pathBox.Paint+=delegate(object sender,PaintEventArgs e) {
            using(var pen=new Pen(Color.FromArgb(157,76,132))) {
                e.Graphics.DrawRectangle(pen,0,0,pathBox.Width-1,pathBox.Height-1);
                e.Graphics.DrawLine(pen,pathBox.Width-48,1,pathBox.Width-48,pathBox.Height-2);
            }
        };
        location.Controls.Add(pathBox,0,1);
        location.SetColumnSpan(pathBox,2);
        layout.Controls.Add(location,0,1);
        launch.Text="Save\n&\nPlay";
        launch.UseMnemonic=false;
        launch.Size=new Size(150,100);
        attach.Size=new Size(150,38);
        directLaunch.AutoSize=true;
        directLaunch.Margin=new Padding(0,2,0,0);
        directLaunch.Text="Skip Battle.net";
        var displayOptions = new FlowLayoutPanel { Dock=DockStyle.Fill, Margin=Padding.Empty, WrapContents=false };
        displayOptions.Controls.Add(directLaunch);
        displayOptions.Controls.Add(new Label { Text="Will disable online multiplayer:", AutoSize=true, Margin=new Padding(24,4,0,0), ForeColor=Color.FromArgb(249,215,123) });
        displayOptions.Controls.Add(tacticalPause);
        displayOptions.Controls.Add(widescreen);
        displayOptions.Controls.Add(largeSelection);
        location.Controls.Add(displayOptions,0,2);
        location.SetColumnSpan(displayOptions,2);
        status.Dock=DockStyle.Fill;
        status.Padding=new Padding(12,8,12,6);
        status.BackColor=Color.FromArgb(231,239,250);
        status.Margin=new Padding(0,0,0,8);
        status.Visible=false;
        hint.Text="HOTKEYS   �   Click a hotkey and press its replacement, then save. Clear removes an assignment.";
        hint.Dock=DockStyle.Fill;
        hint.Margin=new Padding(0,8,0,0);
        hint.Visible=false;
        hotkeys.Dock=DockStyle.Fill;
        hotkeys.Margin=Padding.Empty;
        hotkeys.BackgroundColor=Color.FromArgb(12,29,54);
        hotkeys.DefaultCellStyle.BackColor=Color.FromArgb(12,29,54);
        hotkeys.DefaultCellStyle.ForeColor=Color.FromArgb(236,244,255);
        hotkeys.Columns[1].DefaultCellStyle.ForeColor=Color.FromArgb(71,217,231);
        hotkeys.Columns[2].DefaultCellStyle.ForeColor=Color.FromArgb(211,111,174);
        hotkeys.BorderStyle=BorderStyle.None;
        hotkeys.CellBorderStyle=DataGridViewCellBorderStyle.SingleHorizontal;
        hotkeys.GridColor=Color.FromArgb(43,68,109);
        hotkeys.EnableHeadersVisualStyles=false;
        hotkeys.ColumnHeadersDefaultCellStyle.BackColor=Color.FromArgb(12,29,54);
        hotkeys.ColumnHeadersDefaultCellStyle.ForeColor=Color.FromArgb(246,249,255);
        hotkeys.ColumnHeadersDefaultCellStyle.Font=new Font(Font,FontStyle.Bold);
        hotkeys.ColumnHeadersHeight=36;
        hotkeys.RowTemplate.Height=34;
        foreach(DataGridViewRow row in hotkeys.Rows) row.Height=34;
        hotkeys.DefaultCellStyle.Padding=new Padding(9,3,9,3);
        hotkeys.DefaultCellStyle.SelectionBackColor=Color.FromArgb(35,69,111);
        hotkeys.DefaultCellStyle.SelectionForeColor=ForeColor;
        hotkeys.AlternatingRowsDefaultCellStyle.BackColor=Color.FromArgb(24,43,81);
        hotkeys.AutoSizeColumnsMode=DataGridViewAutoSizeColumnsMode.None;
        hotkeys.Columns[0].AutoSizeMode=DataGridViewAutoSizeColumnMode.Fill;
        hotkeys.Columns[0].MinimumWidth=280;
        hotkeys.Columns[0].DefaultCellStyle.WrapMode=DataGridViewTriState.True;
        hotkeys.Columns[1].Width=180;
        hotkeys.Columns[1].MinimumWidth=180;
        hotkeys.Columns[2].Width=80;
        hotkeys.Columns[2].MinimumWidth=80;
        hotkeys.AutoSizeRowsMode=DataGridViewAutoSizeRowsMode.AllCells;
        foreach(DataGridViewRow row in hotkeys.Rows) row.MinimumHeight=34;
        hotkeys.Columns[2].HeaderText="Clear";
        hotkeys.MinimumSize=Size.Empty;
        hotkeys.Rows[0].DefaultCellStyle.BackColor=Color.FromArgb(37,57,86);
        hotkeys.Rows[0].DefaultCellStyle.Font=new Font(Font,FontStyle.Bold);
        foreach(DataGridViewColumn column in hotkeys.Columns) column.SortMode=DataGridViewColumnSortMode.NotSortable;
        var workspace=new TableLayoutPanel {Dock=DockStyle.Fill,ColumnCount=2,RowCount=1,Margin=Padding.Empty};
        workspace.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        workspace.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,178));
        var bindingPane=new TableLayoutPanel {Dock=DockStyle.Fill,ColumnCount=1,RowCount=2,Margin=Padding.Empty,MinimumSize=Size.Empty};
        bindingPane.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        bindingPane.RowStyles.Add(new RowStyle(SizeType.Absolute,40));
        bindingPane.RowStyles.Add(new RowStyle(SizeType.Percent,100));
        var searchRow=new TableLayoutPanel {Dock=DockStyle.Fill,ColumnCount=3,RowCount=1,Margin=new Padding(0,0,0,8)};
        searchRow.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,62));
        searchRow.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        searchRow.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,76));
        searchRow.Controls.Add(new Label {Text="Search",Dock=DockStyle.Fill,TextAlign=ContentAlignment.MiddleLeft},0,0);
        var search=new TextBox {Dock=DockStyle.Fill,AccessibleName="Search hotkeys by action or key",Margin=new Padding(0,3,8,0)};
        var clearSearch=new Button {Text="Clear",Dock=DockStyle.Fill,FlatStyle=FlatStyle.Flat,BackColor=Color.FromArgb(22,43,79),Margin=Padding.Empty};
        clearSearch.FlatAppearance.BorderColor=Color.FromArgb(157,76,132);
        Action filter=delegate {
            string query=search.Text.Trim();
            hotkeys.CurrentCell=null;
            foreach(DataGridViewRow row in hotkeys.Rows) {
                string action=Convert.ToString(row.Cells[0].Value);
                string key=Convert.ToString(row.Cells[1].Value);
                row.Visible=query.Length==0 || action.IndexOf(query,StringComparison.OrdinalIgnoreCase)>=0 || key.IndexOf(query,StringComparison.OrdinalIgnoreCase)>=0;
            }
        };
        search.TextChanged+=delegate {filter();};
        clearSearch.Click+=delegate {search.Clear();search.Focus();};
        hotkeys.CellValueChanged+=delegate {if(search.TextLength>0) filter();};
        searchRow.Controls.Add(search,1,0);
        searchRow.Controls.Add(clearSearch,2,0);
        bindingPane.Controls.Add(searchRow,0,0);
        bindingPane.Controls.Add(hotkeys,0,1);
        workspace.Controls.Add(bindingPane,0,0);
        var buttons=new FlowLayoutPanel {Dock=DockStyle.Fill,FlowDirection=FlowDirection.TopDown,WrapContents=false,Padding=new Padding(18,0,0,0),Margin=Padding.Empty};
        attach.Margin=new Padding(0,0,0,16);
        launch.Margin=new Padding(0,0,0,16);
        save.Margin=new Padding(0,0,0,8);
        reset.Margin=new Padding(0,0,0,8);
        save.Size=new Size(150,38);
        reset.Size=new Size(150,38);
        reset.Margin=new Padding(0,0,0,20);
        launch.Margin=new Padding(0,0,0,0);
        cancelEdits = new Button {Text="Cancel", Size=new Size(150,38), Margin=new Padding(0,0,0,8)};
        cancelEdits.Click += delegate { CancelHotkeyChanges(); };
        hotkeys.CellValueChanged += delegate { UpdateHotkeyButtonStates(); };
        buttons.Controls.AddRange(new Control[]{attach,save,cancelEdits,reset,launch});
        workspace.Controls.Add(buttons,1,0);
        layout.Controls.Add(workspace,0,5);
        layout.Controls.Add(new Label {Text="Single-player / LAN vs computer opponents  •  Keep this launcher open while playing",Dock=DockStyle.Fill,ForeColor=Color.FromArgb(119,160,199),Font=new Font("Segoe UI",9)},0,7);
        foreach(Button button in new Button[]{launch,attach,browse,save,cancelEdits,reset}) {
            button.FlatStyle=FlatStyle.Flat;
            button.FlatAppearance.BorderColor=Color.FromArgb(157,76,132);
            button.BackColor=Color.FromArgb(22,43,79);
            button.FlatAppearance.MouseOverBackColor=Color.FromArgb(31,60,101);
            button.FlatAppearance.MouseDownBackColor=Color.FromArgb(41,73,118);
            button.ForeColor=Color.FromArgb(241,245,252);
            button.BackColor=Color.FromArgb(43,63,107);
            button.FlatAppearance.BorderColor=Color.FromArgb(64,86,132);
            button.Cursor=Cursors.Hand;
        }
        UpdateHotkeyButtonStates();
        browse.FlatAppearance.BorderSize=0;
        browse.Text="...";
        browse.ForeColor=Color.White;
        browse.Font=new Font("Segoe UI",12,FontStyle.Bold);
        browse.TextAlign=ContentAlignment.MiddleCenter;
        browse.UseVisualStyleBackColor=false;
        browse.BackColor=Color.FromArgb(12,29,54);
        browse.FlatAppearance.MouseOverBackColor=Color.FromArgb(32,66,106);
        browse.FlatAppearance.MouseDownBackColor=Color.FromArgb(10,25,47);
        foreach(Button button in new Button[]{launch}) {button.BackColor=Color.FromArgb(239,175,43);button.ForeColor=Color.FromArgb(10,25,47);button.Font=new Font(Font,FontStyle.Bold);button.FlatAppearance.BorderSize=0;button.FlatAppearance.MouseOverBackColor=Color.FromArgb(250,199,80);button.FlatAppearance.MouseDownBackColor=Color.FromArgb(207,146,35);}
        about.ForeColor=Color.FromArgb(241,245,252);
        about.BackColor=Color.FromArgb(43,63,107);
        about.FlatAppearance.BorderColor=Color.FromArgb(64,86,132);
        search.BackColor=Color.FromArgb(22,43,79);
        search.ForeColor=Color.FromArgb(236,244,255);
        clearSearch.ForeColor=Color.FromArgb(241,245,252);
        clearSearch.BackColor=Color.FromArgb(43,63,107);
        clearSearch.FlatAppearance.BorderColor=Color.FromArgb(64,86,132);
        Controls.Add(layout);
        ResumeLayout(true);
    }

    private void ShowAbout()
    {
        using(var dialog=new Form()) {
            dialog.Text=ModName + " - About";
            dialog.Font=new Font("Segoe UI",10);
            dialog.BackColor=BackColor;
            dialog.ForeColor=ForeColor;
            dialog.ClientSize=new Size(680,560);
            dialog.MinimumSize=new Size(580,500);
            dialog.StartPosition=FormStartPosition.CenterParent;
            dialog.MinimizeBox=false;
            dialog.MaximizeBox=false;
            var shell=new TableLayoutPanel {Dock=DockStyle.Fill,Padding=new Padding(24),ColumnCount=1,RowCount=2};
            shell.RowStyles.Add(new RowStyle(SizeType.Percent,100));
            shell.RowStyles.Add(new RowStyle(SizeType.Absolute,44));
            var content=new FlowLayoutPanel {Dock=DockStyle.Fill,FlowDirection=FlowDirection.TopDown,WrapContents=false,AutoScroll=true};
            Action<string,bool> paragraph=delegate(string text,bool title) {
                content.Controls.Add(new Label {Text=text,AutoSize=true,MaximumSize=new Size(600,0),Font=new Font("Segoe UI",title?13:10,title?FontStyle.Bold:FontStyle.Regular),Margin=new Padding(0,title?12:4,0,8)});
            };
            paragraph("Credits",true);
            paragraph("Mod author: Sloul Des Tucs",false);
            paragraph("Sloul Des Tucs designed the tactical-pause workflow and playtested StarCraft - CmdPause. OpenAI Codex assisted with implementation and the launcher interface.",false);
            paragraph("Disclaimer",true);
            paragraph("StarCraft - CmdPause is an independent fan project for StarCraft: Brood War. It is not affiliated with or endorsed by Blizzard Entertainment. StarCraft and its original assets belong to their respective rights holders.",false);
            paragraph("You need your own installed copy of the game. Single-player and LAN matches against computer opponents are supported. Tactical pause is not synchronized between human LAN players. Game updates or other modifications may affect compatibility. This launcher is provided as-is, without warranty.",false);
            paragraph("Join us !",true);
            paragraph("Join us at Pause Tacticality for more games and RTS featuring tactical pause:",false);
            content.Controls[content.Controls.Count-1].Margin=new Padding(0,4,0,0);
            var community=new LinkLabel {Text="https://steamcommunity.com/groups/pausetacticality",AutoSize=true,Margin=new Padding(0,0,0,14),LinkColor=Color.FromArgb(71,217,231)};
            community.LinkClicked+=delegate {Run(delegate {Process.Start(new ProcessStartInfo("https://steamcommunity.com/groups/pausetacticality") {UseShellExecute=true});});};
            content.Controls.Add(community);
            content.SizeChanged+=delegate {
                foreach(Control item in content.Controls) item.MaximumSize=new Size(Math.Max(200,content.ClientSize.Width-24),0);
            };
            shell.Controls.Add(content,0,0);
            var close=new Button {Text="Close",Size=new Size(100,34),Anchor=AnchorStyles.Right|AnchorStyles.Bottom,DialogResult=DialogResult.OK,FlatStyle=FlatStyle.Flat,BackColor=Color.FromArgb(22,43,79)};
            shell.Controls.Add(close,0,1);
            dialog.AcceptButton=close;
            dialog.CancelButton=close;
            dialog.Controls.Add(shell);
            dialog.ShowDialog(this);
        }
    }

    private void WriteNativeProfile()
    {
        var assigned=new Dictionary<int,int>();
        for(int i=0;i<gameKeys.Count;i++) {
            string name=Convert.ToString(hotkeys.Rows[i].Cells[1].Value);
            assigned[gameKeys[i]]=name=="Unassigned" ? 0 : (int)(Keys)Enum.Parse(typeof(Keys),name);
        }
        var profile=new System.Text.StringBuilder();
        var nativeKeys=new HashSet<int>();
        using(var stream=System.Reflection.Assembly.GetExecutingAssembly().GetManifestResourceStream("NativeCommands"))
        using(var reader=new StreamReader(stream)) {
            string line;
            while((line=reader.ReadLine())!=null) {
                var parts=line.Split('=');int original=int.Parse(parts[1]);
                nativeKeys.Add(original);
                int input=assigned.ContainsKey(original)?assigned[original]:original;
                if(input!=0 && (input<65 || input>90)) throw new InvalidOperationException("Game commands require letter keys. Pause and camera controls can use other keys.");
                profile.Append(parts[0]).Append('=').Append(input==0?"":((char)(input+32)).ToString()).Append('\n');
            }
        }
        string file=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments),"StarCraft","CSettings.json");
        var serializer=new System.Web.Script.Serialization.JavaScriptSerializer();
        var settings=File.Exists(file)?serializer.Deserialize<Dictionary<string,object>>(File.ReadAllText(file)):new Dictionary<string,object>();
        if(settings==null) throw new InvalidOperationException("Cannot read StarCraft settings.");
        settings["Hotkeys"]=profile.ToString();
        Directory.CreateDirectory(Path.GetDirectoryName(file));
        string backup=file+".CmdPause-native-original";
        if(File.Exists(file) && !File.Exists(backup)) File.Copy(file,backup);
        string temporary=file+".CmdPause-native.tmp";
        File.WriteAllText(temporary,serializer.Serialize(settings));
        if(File.Exists(file)) File.Replace(temporary,file,null);else File.Move(temporary,file);
        // Native commands consume their assigned inputs themselves. Keep only
        // pause, camera and other non-command remaps in the keyboard hook.
        foreach(int original in nativeKeys) {
            int input=assigned.ContainsKey(original)?assigned[original]:original;
            if(input!=0) bindings.Remove(input);
        }
    }

    private Process offlineSession;
    private string offlineStopFile;
    private string offlineGamePath;
    private bool offlineFailed;
    private bool WantsOffline { get { return tacticalPause.Checked || widescreen.Checked || largeSelection.Checked; } }

    private void EnsureOfflineSession()
    {
        if (!WantsOffline) return;
        if (offlineSession != null && !offlineSession.HasExited) {
            if (!String.Equals(offlineGamePath, executablePath.Text, StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("Close StarCraft and restart CmdPause after changing the game path during an offline session.");
            return;
        }
        if (offlineFailed) throw new InvalidOperationException("Offline protection is unavailable. Restart CmdPause to retry.");
        offlineFailed = true;
        string executable = executablePath.Text;
        if (!File.Exists(executable)) throw new InvalidOperationException("Choose StarCraft.exe before enabling mod features.");
        string script = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "Widescreen", "work", "offline", "OfflineSession.ps1");
        if (!File.Exists(script)) throw new InvalidOperationException("Offline protection files are missing. Extract the complete package.");
        string folder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "BroodWarTacticalPause");
        Directory.CreateDirectory(folder);
        offlineStopFile = Path.Combine(folder, "offline-stop-" + Guid.NewGuid().ToString("N") + ".txt");
        string arguments = "-NoProfile -ExecutionPolicy Bypass -File \"" + script + "\" -GamePath \"" + executable + "\" -OwnerPid " + Process.GetCurrentProcess().Id + " -StopFile \"" + offlineStopFile + "\"";
        offlineSession = Process.Start(new ProcessStartInfo("powershell.exe", arguments) { UseShellExecute=false, CreateNoWindow=true, RedirectStandardOutput=true });
        string response = offlineSession.StandardOutput.ReadLine();
        if (response != "READY") throw new InvalidOperationException(response ?? "Offline protection could not start.");
        offlineGamePath = executable;
        offlineFailed = false;
    }

    private void SyncOfflineSession()
    {
        if (WantsOffline) { EnsureOfflineSession(); return; }
        // Never lift protection from a running game that may retain modifications.
        if (offlineSession != null && !offlineSession.HasExited) {
            var games = Process.GetProcessesByName("StarCraft");
            try {
                if (games.Length == 0) {
                    File.WriteAllText(offlineStopFile, "stop");
                    if (!offlineSession.WaitForExit(5000)) throw new InvalidOperationException("Offline protection is still closing. Try again shortly.");
                    offlineSession.Dispose(); offlineSession=null; offlineGamePath=null;
                }
            } finally { foreach(var process in games) process.Dispose(); }
        }
    }

    private void LaunchGame()
    {
        string executable = executablePath.Text;
        if (!File.Exists(executable)) {
            BrowseExecutable();
            executable = executablePath.Text;
            if (!File.Exists(executable)) return;
        }
        ValidateExecutable(executable);
        string path = executable;
        if (!directLaunch.Checked) {
            string parent = Path.GetDirectoryName(Path.GetDirectoryName(executable));
            path = Path.Combine(parent, "StarCraft Launcher.exe");
            if (!File.Exists(path)) throw new InvalidOperationException("Battle.net launcher not found beside this installation. Enable direct launch or choose the game's x86_64 executable.");
        }
        var running=Process.GetProcessesByName("StarCraft");
        try { if(running.Length>0) throw new InvalidOperationException("Close StarCraft before applying command hotkeys."); }
        finally { foreach(var process in running) process.Dispose(); }
        if (WidescreenRunning) throw new InvalidOperationException("A widescreen session is already starting or running.");
        SyncOfflineSession();
        WriteNativeProfile();
        if (widescreen.Checked) {
            string root = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "Widescreen");
            string python = Path.Combine(root,"runtime", "python.exe");
            if (!File.Exists(python) || !File.Exists(Path.Combine(root,"StartupMap.exe")))
                throw new InvalidOperationException("Widescreen files are missing. Extract the complete StarCraft - CmdPause package.");
            widescreenSession = new Process();
            widescreenSession.StartInfo = new ProcessStartInfo(python, "-u work/widescreen-test/StartupSession.py \"" + executable + "\" \"" + path + "\"") {
                WorkingDirectory=root, UseShellExecute=false, CreateNoWindow=true,
                RedirectStandardOutput=true, RedirectStandardError=true
            };
            DataReceivedEventHandler receive = delegate(object sender, DataReceivedEventArgs args) {
                if (args.Data == null || IsDisposed) return;
                try { BeginInvoke((Action)delegate {
                    status.Text=args.Data;
                    if (args.Data.StartsWith("ERROR:")) MessageBox.Show(this,args.Data,ModName,MessageBoxButtons.OK,MessageBoxIcon.Warning);
                }); } catch (InvalidOperationException) { }
            };
            widescreenSession.OutputDataReceived += receive;
            widescreenSession.ErrorDataReceived += receive;
            widescreenSession.EnableRaisingEvents = true;
            widescreenSession.Exited += delegate(object sender, EventArgs args) {
                var finished = (Process)sender;
                if (finished.ExitCode == 0 || IsDisposed) return;
                try { BeginInvoke((Action)delegate { MessageBox.Show(this,
                    "The widescreen session could not finish normally. Diagnostic logs are in the Widescreen/work/widescreen-test folder. You can uncheck Widescreen and launch again after closing StarCraft.",
                    ModName, MessageBoxButtons.OK, MessageBoxIcon.Warning); }); } catch (InvalidOperationException) { }
            };
            widescreenSession.Start();
            widescreenSession.BeginOutputReadLine(); widescreenSession.BeginErrorReadLine();
            return;
        }
        Process.Start(new ProcessStartInfo(path) {
            Arguments = directLaunch.Checked ? "-launch" : "",
            WorkingDirectory = Path.GetDirectoryName(path), UseShellExecute = true
        });
        status.Text = "Waiting for StarCraft. Hotkeys will enable automatically.";
    }

    private void Attach()
    {
        Process[] matches = Process.GetProcessesByName("StarCraft");
        try
        {
            if (matches.Length == 0) { status.Text = "Waiting for StarCraft. Hotkeys will enable automatically."; return; }
            if (matches.Length != 1) throw new InvalidOperationException("Start exactly one StarCraft game first.");
            Process candidate = matches[0];
            ProcessModule module = candidate.MainModule;
            if (module.FileVersionInfo.FileVersion != "1.23.10.13515")
                throw new InvalidOperationException("This launcher supports StarCraft 1.23.10.13515 x64.");
            handle = OpenProcess(0x38, false, candidate.Id);
            if (handle == IntPtr.Zero) throw MemoryError("Cannot access StarCraft");
            imageBase = module.BaseAddress;
            byte[] code = Read(0x307045, Signature.Length);
            for (int i = 0; i < code.Length; ++i)
                if (code[i] != Signature[i])
                    throw new InvalidOperationException("The game's frame update does not match the supported x64 build.");
            byte[] stateCode = Read(0x350D20, GameStateSignature.Length);
            for (int i = 0; i < stateCode.Length; i++)
                if (stateCode[i] != GameStateSignature[i])
                    throw new InvalidOperationException("The game's screen-state check does not match the supported build.");
            game = candidate;
            attach.Text = "Disable keybinds";
            status.Text = "Hotkeys enabled automatically. Enter a single-player or LAN-vs-computer match and use your Tactical Pause key.";
        }
        finally
        {
            foreach (Process candidate in matches)
                if (candidate != game) candidate.Dispose();
            if (game == null && handle != IntPtr.Zero) CloseGameHandle();
        }
    }

    private void Detach()
    {
        ReleaseKeys();
        if (game == null) return;
        if (!game.HasExited) Resume();
        CloseGameHandle();
        attach.Text = "Enable keybinds";
        status.Text = "Tactical pause disabled.";
    }

    private void CloseGameHandle()
    {
        pauseIndicator.Hide();
        if (handle != IntPtr.Zero) CloseHandle(handle);
        handle = IntPtr.Zero;
        if (game != null) game.Dispose();
        game = null;
        heldDeadline = null;
        ownsHold = false;
    }

    private readonly PauseIndicator pauseIndicator = new PauseIndicator();

    private static bool IsGameplayScreen(uint state, uint menu)
    {
        return state == 3 && menu == 0;
    }

    private void UpdatePauseIndicator()
    {
        uint foregroundPid;
        IntPtr window = GetForegroundWindow();
        GetWindowThreadProcessId(window, out foregroundPid);
        if (!ownsHold || !heldDeadline.HasValue || game == null || game.HasExited || foregroundPid != (uint)game.Id) {
            pauseIndicator.Hide();
            return;
        }
        // Hide first on a failed read rather than leave an obsolete label visible.
        bool gameplay;
        try { gameplay = IsGameplayScreen(ReadUInt(GameStateOffset), ReadUInt(MenuOffset)); }
        catch { pauseIndicator.Hide(); throw; }
        if (!gameplay) { pauseIndicator.Hide(); return; }
        pauseIndicator.Follow(window);
    }

    private void StopTraining()
    {
        if (trainingStopFile != null) File.WriteAllText(trainingStopFile, "stop");
        if (trainingSession == null) return;
        if (!trainingSession.HasExited) trainingSession.WaitForExit(3000);
        if (!trainingSession.HasExited) throw new InvalidOperationException("Training queue cleanup is still finishing. Please try again shortly.");
        trainingSession.Dispose(); trainingSession = null;
    }

    private void SyncTraining()
    {
        if (DateTime.UtcNow < nextTrainingCheck) return;
        nextTrainingCheck = DateTime.UtcNow.AddSeconds(1);
        if (!tacticalPause.Checked) { if (trainingSession != null) StopTraining(); return; }
        if (trainingSession != null) {
            if (!trainingSession.HasExited) return;
            int result = trainingSession.ExitCode;
            trainingSession.Dispose(); trainingSession = null;
            if (result != 0 && game != null && !game.HasExited && game.Id == trainingAttemptPid) {
                status.Text = "Paused training queue support stopped. Details: Widescreen/work/training/training-error.txt.";
                return;
            }
        }
        if (game == null || game.HasExited) { trainingAttemptPid = 0; return; }
        int pid = game.Id;
        if (trainingAttemptPid == pid) return;
        trainingAttemptPid = pid;
        string root = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "Widescreen");
        string python = Path.Combine(root, "runtime", "python.exe");
        string script = Path.Combine(root, "work", "training", "TrainingService.py");
        if (!File.Exists(python) || !File.Exists(script)) throw new InvalidOperationException("Training queue files are missing. Extract the complete StarCraft - CmdPause package.");
        string settings = Path.GetDirectoryName(tacticalPausePreference);
        Directory.CreateDirectory(settings);
        trainingStopFile = Path.Combine(settings, "training-stop-" + Process.GetCurrentProcess().Id + ".txt");
        if (File.Exists(trainingStopFile)) File.Delete(trainingStopFile);
        trainingSession = Process.Start(new ProcessStartInfo(python,
            "\"" + script + "\" --stop \"" + trainingStopFile + "\" --parent " + Process.GetCurrentProcess().Id + " --game " + pid) {
            WorkingDirectory = root, UseShellExecute = false, CreateNoWindow = true
        });
    }

    private void StopLargeSelection()
    {
        if (selectionStopFile != null) File.WriteAllText(selectionStopFile, "stop");
        if (selectionSession != null) {
            // Allow the game-thread cleanup to remove circles and restore callbacks.
            if (!selectionSession.HasExited) selectionSession.WaitForExit(3000);
            if (!selectionSession.HasExited) throw new InvalidOperationException("Selection cleanup is still finishing. Return to the game briefly, then try again.");
            selectionSession.Dispose(); selectionSession = null;
        }
    }

    private void SyncLargeSelection()
    {
        if (DateTime.UtcNow < nextSelectionCheck) return;
        nextSelectionCheck = DateTime.UtcNow.AddSeconds(1);
        if (!largeSelection.Checked) { if (selectionSession != null) StopLargeSelection(); return; }
        if (selectionSession != null) {
            if (!selectionSession.HasExited) return;
            int result = selectionSession.ExitCode;
            selectionSession.Dispose(); selectionSession = null;
            bool gameStillRunning = false;
            try { using (var process = Process.GetProcessById(selectionAttemptPid)) gameStillRunning = !process.HasExited; }
            catch (ArgumentException) { }
            if (result != 0 && gameStillRunning) {
                status.Text = "Larger selections stopped. See Widescreen/work/selection-limit/circles-error.txt.";
                MessageBox.Show(this, "Larger selections could not continue. Uncheck and recheck the option to retry. Details are in Widescreen/work/selection-limit/circles-error.txt.", ModName, MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }
        }
        Process[] matches = Process.GetProcessesByName("StarCraft");
        try {
            if (matches.Length != 1) { if (matches.Length == 0) selectionAttemptPid = 0; return; }
            int pid = matches[0].Id;
            if (selectionAttemptPid == pid) return;
            selectionAttemptPid = pid;
            string root = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "Widescreen");
            string python = Path.Combine(root, "runtime", "python.exe");
            string script = Path.Combine(root, "work", "selection-limit", "SelectionService.py");
            if (!File.Exists(python) || !File.Exists(script)) throw new InvalidOperationException("Larger-selection files are missing. Extract the complete StarCraft - CmdPause package.");
            string settings = Path.GetDirectoryName(selectionPreference);
            Directory.CreateDirectory(settings);
            selectionStopFile = Path.Combine(settings, "selection-stop-" + Process.GetCurrentProcess().Id + ".txt");
            if (File.Exists(selectionStopFile)) File.Delete(selectionStopFile);
            selectionSession = Process.Start(new ProcessStartInfo(python,
                "\"" + script + "\" --stop \"" + selectionStopFile + "\" --parent " + Process.GetCurrentProcess().Id + " --game " + pid) {
                WorkingDirectory = root, UseShellExecute = false, CreateNoWindow = true
            });
        } finally { foreach (Process process in matches) process.Dispose(); }
    }

    private void Poll()
    {
        if (offlineFailed) return;
        SyncGameOptionLock();
        SyncOfflineSession();
        SyncLargeSelection();
        SyncTraining();
        UpdatePauseIndicator();
        if (game == null) {
            if (autoEnable && keyboardHook != IntPtr.Zero && discoveryClock.ElapsedMilliseconds >= nextDiscovery) {
                nextDiscovery = discoveryClock.ElapsedMilliseconds + 1000;
                Attach();
            }
            return;
        }
        if (game.HasExited) {
            Detach();
            attach.Text = autoEnable ? "Disable keybinds" : "Enable keybinds";
            if (autoEnable) status.Text = "Waiting for StarCraft to restart.";
            return;
        }
        // Release our scheduler hold before native menus perform save/load work.
        // Do not automatically reapply it: a load may still be transitioning back
        // through gameplay state, and holding again would stall that transition.
        if (ownsHold && !IsGameplayScreen(ReadUInt(GameStateOffset), ReadUInt(MenuOffset))) {
            Resume();
            status.Text = "Tactical pause released for the game menu or a game transition.";
            return;
        }
        if (heldDeadline.HasValue && elapsed.ElapsedMilliseconds >= nextRenewal)
        {
            if (Read(HoldOffset, 1)[0] != 1)
            {
                EndPauseAfterGameReset();
                return;
            }
            if (ReadUInt(DeadlineOffset) != heldDeadline.Value)
            {
                Resume();
                status.Text = "StarCraft reset the scheduler. Tactical pause ended.";
                return;
            }
            if (!Renew()) return;
        }
    }

    private void SyncGameOptionLock()
    {
        if (DateTime.UtcNow < nextOptionLockCheck) return;
        nextOptionLockCheck = DateTime.UtcNow.AddMilliseconds(250);
        Process[] games = Process.GetProcessesByName("StarCraft");
        bool running;
        try { running = games.Length > 0; }
        finally { foreach (Process process in games) process.Dispose(); }
        if (running == gameOptionsLocked) return;
        gameOptionsLocked = running;
        tacticalPause.Enabled = !running;
        widescreen.Enabled = !running;
        largeSelection.Enabled = !running;
        if (running) status.Text = "Game options are locked while StarCraft is running.";
        else if (status.Text == "Game options are locked while StarCraft is running.")
            status.Text = "StarCraft closed. Game options are available again.";
    }

    private void Pause()
    {
        if (!tacticalPause.Checked || !IsGameplayScreen(ReadUInt(GameStateOffset), ReadUInt(MenuOffset))) return;
        if (Read(HoldOffset, 1)[0] != 0)
            throw new InvalidOperationException("StarCraft is already holding its scheduler.");
        EnsureOfflineSession();
        startDeadline = ReadUInt(DeadlineOffset);
        elapsed.Restart();
        Write(HoldOffset, new byte[] { 1 });
        ownsHold = true;
        if (Read(HoldOffset, 1)[0] != 1)
            throw new InvalidOperationException("StarCraft did not retain the scheduler hold.");
        if (!Renew()) return;
        UpdatePauseIndicator();
        status.Text = "Paused. Queue orders, then press your Tactical Pause key to resume.";
    }

    private uint EstimatedGameTick()
    {
        return unchecked(startDeadline + (uint)elapsed.ElapsedMilliseconds);
    }

    private bool Renew()
    {
        // The scheduler may finish its current frame while the hold is being
        // established. Retry the short deadline write before reporting failure.
        for (int attempt = 0; attempt < 8; ++attempt) {
            if (Read(HoldOffset, 1)[0] != 1) {
                EndPauseAfterGameReset();
                return false;
            }
            uint future = unchecked(EstimatedGameTick() + HoldMilliseconds);
            Write(DeadlineOffset, BitConverter.GetBytes(future));
            if (ReadUInt(DeadlineOffset) == future) {
                heldDeadline = future;
                nextRenewal = elapsed.ElapsedMilliseconds + 500;
                return true;
            }
            System.Threading.Thread.Sleep(2);
        }
        throw new InvalidOperationException("StarCraft kept changing its frame deadline. Tactical pause was released safely.");
    }

    private void EndPauseAfterGameReset()
    {
        pauseIndicator.Hide();
        ownsHold = false;
        heldDeadline = null;
        elapsed.Stop();
        status.Text = "StarCraft resumed its scheduler. Tactical pause ended.";
    }

    private void Resume()
    {
        pauseIndicator.Hide();
        try
        {
            if (heldDeadline.HasValue && ReadUInt(DeadlineOffset) == heldDeadline.Value)
                Write(DeadlineOffset, BitConverter.GetBytes(EstimatedGameTick()));
        }
        finally
        {
            if (ownsHold && Read(HoldOffset, 1)[0] == 1)
                Write(HoldOffset, new byte[] { 0 });
            ownsHold = false;
            heldDeadline = null;
        }
        status.Text = "Running. Use your Tactical Pause key to pause.";
    }

    private byte[] Read(int offset, int count)
    {
        byte[] bytes = new byte[count];
        UIntPtr transferred;
        if (!ReadProcessMemory(handle, IntPtr.Add(imageBase, offset), bytes, (UIntPtr)count,
                out transferred) || transferred.ToUInt64() != (ulong)count)
            throw MemoryError("Could not read StarCraft's scheduling data");
        return bytes;
    }

    private uint ReadUInt(int offset) { return BitConverter.ToUInt32(Read(offset, 4), 0); }

    private void Write(int offset, byte[] bytes)
    {
        UIntPtr transferred;
        if (!WriteProcessMemory(handle, IntPtr.Add(imageBase, offset), bytes, (UIntPtr)bytes.Length,
                out transferred) || transferred.ToUInt64() != (ulong)bytes.Length)
            throw MemoryError("Could not write StarCraft's scheduling data");
    }

    private static Exception MemoryError(string message)
    {
        return new InvalidOperationException(message + " (Windows error " + Marshal.GetLastWin32Error() + ").");
    }

    private void Run(Action action)
    {
        try { action(); }
        catch (Exception error)
        {
            string message = error.Message;
            if (ownsHold)
            {
                try { Resume(); } catch (Exception restoreError) {
                    message += " Could not restore scheduling: " + restoreError.Message;
                    timer.Stop();
                }
            }
            status.Text = message;
            if (message != lastReportedError) {
                lastReportedError = message;
                MessageBox.Show(this, message, ModName, MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        }
    }
}

// An external, non-activating overlay: never intercepts game clicks or keys.
internal sealed class PauseIndicator : Form
{
    [StructLayout(LayoutKind.Sequential)] private struct Rect { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] private static extern bool GetClientRect(IntPtr window, out Rect rect);
    [DllImport("user32.dll")] private static extern bool ClientToScreen(IntPtr window, ref Point point);
    [DllImport("user32.dll")] private static extern bool IsIconic(IntPtr window);
    [DllImport("user32.dll")] private static extern bool SetWindowPos(IntPtr window, IntPtr after, int x, int y, int cx, int cy, uint flags);

    public PauseIndicator()
    {
        FormBorderStyle=FormBorderStyle.None;
        ShowInTaskbar=false;
        StartPosition=FormStartPosition.Manual;
        BackColor=Color.Magenta;
        TransparencyKey=Color.Magenta;
        AutoScaleMode=AutoScaleMode.None;
        DoubleBuffered=true;
    }
    protected override bool ShowWithoutActivation { get { return true; } }
    protected override CreateParams CreateParams {
        get { var p=base.CreateParams; p.ExStyle |= 0x08000000 | 0x00000020 | 0x00000080 | 0x00080000; return p; }
    }
    protected override void WndProc(ref Message m)
    {
        if(m.Msg==0x0084) { m.Result=new IntPtr(-1); return; }
        if(m.Msg==0x0021) { m.Result=new IntPtr(3); return; }
        base.WndProc(ref m);
    }
    internal static Rectangle IndicatorBounds(Rectangle client)
    {
        // Classic Brood War uses a centered 4:3 viewport, as in the reference.
        double scale=Math.Min(client.Width/640.0,client.Height/480.0);
        int left=client.Left+(int)Math.Round((client.Width-640*scale)/2);
        int top=client.Top+(int)Math.Round((client.Height-480*scale)/2);
        return new Rectangle(left+(int)Math.Round(563*scale),top+(int)Math.Round(20*scale),
            Math.Max(1,(int)Math.Round(68*scale)),Math.Max(1,(int)Math.Round(17*scale)));
    }
    public void Follow(IntPtr window)
    {
        Rect r; Point origin=Point.Empty;
        if(IsIconic(window) || !GetClientRect(window,out r) || !ClientToScreen(window,ref origin) || r.Right<=0 || r.Bottom<=0) { Hide(); return; }
        Rectangle target=IndicatorBounds(new Rectangle(origin.X,origin.Y,r.Right,r.Bottom));
        if(Bounds!=target) { Bounds=target; Invalidate(); }
        if(!Visible) Show();
        SetWindowPos(Handle,new IntPtr(-1),0,0,0,0,0x0013); // topmost, no move/size/activation
    }
    protected override void OnPaint(PaintEventArgs e)
    {
        base.OnPaint(e);
        using(var font=new Font("Arial",Math.Max(9,ClientSize.Height*0.65f),FontStyle.Bold,GraphicsUnit.Pixel)) {
            var flags=TextFormatFlags.Right|TextFormatFlags.VerticalCenter|TextFormatFlags.NoPadding|TextFormatFlags.SingleLine;
            Rectangle text=ClientRectangle; text.Width-=3; text.Height-=3;
            var shadow=text; shadow.Offset(2,2);
            TextRenderer.DrawText(e.Graphics,"Paused",font,shadow,Color.Black,flags);
            TextRenderer.DrawText(e.Graphics,"Paused",font,text,Color.FromArgb(255,220,80),flags);
        }
    }
}

