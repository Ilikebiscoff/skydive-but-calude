// Hands.exe: a small launcher. It unpacks Hands, makes sure uv (which runs it) is installed,
// then opens setup the first time and the pop-up after that.
using System; using System.Diagnostics; using System.Drawing; using System.IO; using System.IO.Compression;
using System.Net; using System.Security.Cryptography;
using System.Reflection; using System.Text; using System.Text.RegularExpressions;
using System.Threading; using System.Windows.Forms;
[assembly: AssemblyTitle("Hands")] [assembly: AssemblyProduct("Hands")]
[assembly: AssemblyDescription("Talk to your PC and Claude works it")] [assembly: AssemblyVersion("1.0.0.0")]

static class Launcher {
    static readonly string User = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
    static readonly string Dir = Path.Combine(User, ".hands");
    static readonly string App = Path.Combine(Dir, "hands.py");
    static readonly string Local = Path.Combine(User, @".local\bin");

    // uv, from its makers' page on PyPI (pypi.org/project/uv). Only this exact file is accepted.
    // Hands.bat.template has the same two lines; build.py checks they match.
    const string UvUrl = "https://files.pythonhosted.org/packages/bf/58/06a44d31faa6c149eb8ff52b5f8788a1a7ab49a99600d648c49c96d0f53d/uv-0.14.0-py3-none-win_amd64.whl";
    const string UvSha256 = "bf2aa77b0798ddc74520593c4a89f37deca603761eec08a792587a934f42ecb3";

    [STAThread] static void Main(string[] args) {
        Application.EnableVisualStyles();
        try { Unpack(); } catch (Exception e) { Fail("Couldn't unpack Hands.", e.Message); return; }
        string uvw = Find("uvw.exe");
        bool python = uvw != null && Run(Path.Combine(Path.GetDirectoryName(uvw), "uv.exe"),
                                         "python find --managed-python 3.12") == null;
        if (!python) {
            string problem = null;
            var form = new Form { Text = "Hands", ClientSize = new Size(380, 90), StartPosition =
                FormStartPosition.CenterScreen, FormBorderStyle = FormBorderStyle.FixedDialog,
                ControlBox = false, BackColor = Color.FromArgb(38, 38, 36), TopMost = true };
            form.Controls.Add(new Label { Text = "Getting Hands ready. This takes about a minute...",
                Dock = DockStyle.Fill, ForeColor = Color.White, Font = new Font("Segoe UI", 10),
                TextAlign = ContentAlignment.MiddleCenter });
            form.Shown += delegate { new Thread(delegate() {
                problem = Prepare(); form.BeginInvoke((Action)form.Close); }) { IsBackground = true }.Start(); };
            Application.Run(form);
            if (problem != null) { Fail("Couldn't get Hands ready.", problem); return; }
            uvw = Find("uvw.exe");
        }
        bool setup = !File.Exists(Path.Combine(Dir, "ready")) || Array.IndexOf(args, "--setup") >= 0;
        string cmd = setup ? "run --no-project --managed-python --python 3.12 python \"" + App + "\""
                           : "run --script \"" + App + "\" --open";
        try { Process.Start(new ProcessStartInfo(uvw, cmd) { UseShellExecute = false, WorkingDirectory = Dir }); }
        catch (Exception e) { Fail("Couldn't start Hands.", e.Message); }
    }

    static byte[] Resource(string name) {
        using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream(name))
        using (var m = new MemoryStream()) { s.CopyTo(m); return m.ToArray(); }
    }

    static Version VersionOf(string code) {
        var m = Regex.Match(code, "^VERSION = \"([\\d.]+)\"", RegexOptions.Multiline);
        return m.Success ? new Version(m.Groups[1].Value) : new Version(0, 0);
    }

    static void Unpack() {
        Directory.CreateDirectory(Dir);
        byte[] mine = Resource("hands.py");  // never replaces a newer version that updated itself
        if (!File.Exists(App) || VersionOf(Encoding.UTF8.GetString(mine)) > VersionOf(File.ReadAllText(App)))
            File.WriteAllBytes(App, mine);
        File.WriteAllBytes(Path.Combine(Dir, "hands.ico"), Resource("hands.ico"));
        string me = Assembly.GetExecutingAssembly().Location, copy = Path.Combine(Dir, "Hands.exe");
        if (!string.Equals(me, copy, StringComparison.OrdinalIgnoreCase))
            try { File.Copy(me, copy, true); } catch (IOException) { }  // that copy is open
    }

    static string Find(string exe) {
        foreach (string d in (Local + ";" + Environment.GetEnvironmentVariable("PATH")).Split(';'))
            try { if (d.Trim() != "" && File.Exists(Path.Combine(d.Trim(), exe))) return Path.Combine(d.Trim(), exe); }
            catch (ArgumentException) { }
        return null;
    }

    static string Prepare() {
        if (Find("uvw.exe") == null) {
            try { Fetch(UvUrl, UvSha256, Local); } catch (Exception e) { return "uv, the tool that runs Hands: " + e.Message; }
            if (Find("uvw.exe") == null) return "uv didn't install.";
        }
        return Run(Path.Combine(Path.GetDirectoryName(Find("uvw.exe")), "uv.exe"), "python install 3.12");
    }

    // Download uv, check it's exactly the expected file, and only then unpack its programs.
    static void Fetch(string url, string sha256, string folder) {
        ServicePointManager.SecurityProtocol |= (SecurityProtocolType)3072;  // TLS 1.2
        byte[] data;
        using (var web = new WebClient()) data = web.DownloadData(url);
        string got;
        using (var sha = SHA256.Create()) got = BitConverter.ToString(sha.ComputeHash(data)).Replace("-", "");
        if (!string.Equals(got, sha256, StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("the download isn't the file it should be, so it wasn't used.");
        Directory.CreateDirectory(folder);
        using (var zip = new ZipArchive(new MemoryStream(data)))
            foreach (var part in zip.Entries)
                if (part.Name == "uv.exe" || part.Name == "uvw.exe" || part.Name == "uvx.exe")
                    using (var from = part.Open()) using (var to = File.Create(Path.Combine(folder, part.Name))) from.CopyTo(to);
    }

    // null if it worked, otherwise what it said
    static string Run(string exe, string args) {
        try {
            var i = new ProcessStartInfo(exe, args) { UseShellExecute = false, CreateNoWindow = true,
                RedirectStandardOutput = true, RedirectStandardError = true, RedirectStandardInput = true };
            i.EnvironmentVariables.Remove("PSModulePath");
            var said = new StringBuilder();
            using (var p = new Process { StartInfo = i }) {
                DataReceivedEventHandler hear = delegate(object o, DataReceivedEventArgs e) {
                    if (e.Data != null) lock (said) said.AppendLine(e.Data); };
                p.OutputDataReceived += hear; p.ErrorDataReceived += hear;
                p.Start(); p.StandardInput.Close(); p.BeginOutputReadLine(); p.BeginErrorReadLine(); p.WaitForExit();
                return p.ExitCode == 0 ? null : "(" + p.ExitCode + ") " + said;
            }
        } catch (Exception e) { return e.Message; }
    }

    static void Fail(string what, string why) {
        if (why.Length > 900) why = why.Substring(why.Length - 900);
        MessageBox.Show(what + " Send a picture of this to Claude:\n\n" + why, "Hands",
                        MessageBoxButtons.OK, MessageBoxIcon.Error);
    }
}
