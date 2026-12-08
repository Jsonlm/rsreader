using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("RS Reader Setup")]
[assembly: AssemblyProduct("RS Reader")]
[assembly: AssemblyCompany("RS Reader contributors")]
[assembly: AssemblyDescription("Instalador de RS Reader para Windows")]

internal static class Bootstrapper
{
    private const string PayloadResource = "RSReader.Payload.zip";
    private const string LicenseResource = "RSReader.License.txt";
    private const string AppExe = "RSReader.exe";
    private static readonly Color Background = Color.FromArgb(17, 22, 30);
    private static readonly Color Surface = Color.FromArgb(34, 41, 52);
    private static readonly Color Foreground = Color.FromArgb(238, 243, 250);
    private static readonly Color Muted = Color.FromArgb(166, 180, 199);
    private static readonly Color Accent = Color.FromArgb(18, 139, 220);

    [STAThread]
    private static int Main(string[] args)
    {
        if (args.Length > 0 && String.Equals(args[0], "--verify-package", StringComparison.OrdinalIgnoreCase))
            return VerifyPackage();
        if (args.Length > 0 && String.Equals(args[0], "--uninstall-final", StringComparison.OrdinalIgnoreCase))
            return FinishUninstall(args.Length > 1 ? args[1] : "");
        if (args.Length > 0 && String.Equals(args[0], "--uninstall", StringComparison.OrdinalIgnoreCase))
            return BeginUninstall();

        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new InstallerForm());
        return 0;
    }

    private static int VerifyPackage()
    {
        try
        {
            using (Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(PayloadResource))
            using (ZipArchive archive = new ZipArchive(stream, ZipArchiveMode.Read))
            {
                bool hasApp = false;
                bool hasInternal = false;
                long total = 0;
                int count = 0;
                foreach (ZipArchiveEntry entry in archive.Entries)
                {
                    string name = entry.FullName.Replace('\\', '/');
                    if (String.Equals(name, AppExe, StringComparison.OrdinalIgnoreCase)) hasApp = true;
                    if (name.StartsWith("_internal/", StringComparison.OrdinalIgnoreCase)) hasInternal = true;
                    using (Stream content = entry.Open())
                    {
                        byte[] buffer = new byte[65536];
                        int read;
                        while ((read = content.Read(buffer, 0, buffer.Length)) > 0) total += read;
                    }
                    count++;
                }
                if (!hasApp || !hasInternal || count < 10 || total == 0) return 2;
                return 0;
            }
        }
        catch { return 1; }
    }

    private sealed class InstallerForm : Form
    {
        private readonly TextBox destination;
        private readonly CheckBox desktopShortcut;
        private readonly CheckBox openAfterInstall;
        private readonly CheckBox acceptLicense;
        private readonly Button installButton;
        private readonly ProgressBar progress;
        private readonly Label status;
        private readonly BackgroundWorker worker;
        private bool installed;

        public InstallerForm()
        {
            Text = "RS Reader Setup";
            ClientSize = new Size(640, 500);
            MinimumSize = MaximumSize = Size;
            StartPosition = FormStartPosition.CenterScreen;
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            BackColor = Background;
            ForeColor = Foreground;
            Font = new Font("Segoe UI", 9F);

            Panel header = new Panel { Dock = DockStyle.Top, Height = 120, BackColor = Background, Padding = new Padding(28, 22, 28, 16) };
            Panel logo = new Panel { Location = new Point(28, 28), Size = new Size(46, 46), BackColor = Accent };
            logo.Paint += delegate(object sender, PaintEventArgs e) {
                using (Font f = new Font("Segoe UI", 14F, FontStyle.Bold))
                using (Brush b = new SolidBrush(Color.White))
                    e.Graphics.DrawString("RS", f, b, new PointF(7, 9));
            };
            Label title = new Label { Text = "RS Reader", Location = new Point(88, 25), AutoSize = true, Font = new Font("Segoe UI", 19F, FontStyle.Bold), ForeColor = Foreground };
            Label subtitle = new Label { Text = "Instala la aplicación para explorar unidades y discos de Linux en Windows.", Location = new Point(90, 66), AutoSize = true, ForeColor = Muted };
            header.Controls.Add(logo); header.Controls.Add(title); header.Controls.Add(subtitle);
            Controls.Add(header);

            Panel body = new Panel { Location = new Point(24, 132), Size = new Size(592, 288), BackColor = Surface };
            Label heading = new Label { Text = "Instalación para tu usuario", Location = new Point(22, 18), AutoSize = true, Font = new Font("Segoe UI", 12F, FontStyle.Bold) };
            Label pathLabel = new Label { Text = "Carpeta de instalación", Location = new Point(22, 62), AutoSize = true, ForeColor = Muted };
            destination = new TextBox { Location = new Point(22, 87), Size = new Size(424, 28), Text = DefaultInstallDirectory(), BackColor = Color.FromArgb(24, 30, 39), ForeColor = Foreground, BorderStyle = BorderStyle.FixedSingle, Font = new Font("Segoe UI", 9F) };
            Button browse = MakeButton("Examinar…", false);
            browse.Location = new Point(456, 84); browse.Size = new Size(112, 33);
            browse.Click += BrowseForFolder;
            desktopShortcut = new CheckBox { Text = "Crear acceso directo en el escritorio", Location = new Point(22, 133), AutoSize = true, Checked = true, ForeColor = Foreground };
            openAfterInstall = new CheckBox { Text = "Abrir RS Reader al terminar", Location = new Point(22, 164), AutoSize = true, Checked = true, ForeColor = Foreground };
            acceptLicense = new CheckBox { Text = "Acepto los términos de la licencia GPL-2.0-only", Location = new Point(22, 205), AutoSize = true, ForeColor = Foreground };
            acceptLicense.CheckedChanged += delegate { installButton.Enabled = acceptLicense.Checked; };
            LinkLabel license = new LinkLabel { Text = "Leer licencia", Location = new Point(22, 235), AutoSize = true, LinkColor = Color.FromArgb(106, 190, 249), ActiveLinkColor = Color.White };
            license.LinkClicked += delegate { ShowLicense(); };
            body.Controls.Add(heading); body.Controls.Add(pathLabel); body.Controls.Add(destination); body.Controls.Add(browse);
            body.Controls.Add(desktopShortcut); body.Controls.Add(openAfterInstall); body.Controls.Add(acceptLicense); body.Controls.Add(license);
            Controls.Add(body);

            status = new Label { Text = "La aplicación se instalará solo para tu cuenta. No necesitas Python.", Location = new Point(28, 430), Size = new Size(584, 22), ForeColor = Muted, AutoEllipsis = true };
            progress = new ProgressBar { Location = new Point(28, 456), Size = new Size(584, 8), Style = ProgressBarStyle.Continuous, Visible = false };
            Controls.Add(status); Controls.Add(progress);
            installButton = MakeButton("Instalar", true);
            installButton.Location = new Point(472, 464); installButton.Size = new Size(140, 30); installButton.Anchor = AnchorStyles.Bottom | AnchorStyles.Right;
            installButton.Enabled = false;
            installButton.Click += InstallClicked;
            Controls.Add(installButton);

            worker = new BackgroundWorker { WorkerReportsProgress = true };
            worker.DoWork += ExtractPayload;
            worker.ProgressChanged += delegate(object sender, ProgressChangedEventArgs e) { progress.Value = Math.Max(0, Math.Min(100, e.ProgressPercentage)); status.Text = "Instalando archivos de la aplicación… " + e.ProgressPercentage + "%"; };
            worker.RunWorkerCompleted += InstallFinished;
        }

        private static string DefaultInstallDirectory()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "RS Reader");
        }

        private Button MakeButton(string text, bool primary)
        {
            Button button = new Button { Text = text, FlatStyle = FlatStyle.Flat, BackColor = primary ? Accent : Surface, ForeColor = Color.White, Font = new Font("Segoe UI", 9F, FontStyle.Bold), Cursor = Cursors.Hand, UseVisualStyleBackColor = false };
            button.FlatAppearance.BorderSize = primary ? 0 : 1;
            button.FlatAppearance.BorderColor = Color.FromArgb(83, 98, 116);
            button.FlatAppearance.MouseOverBackColor = Color.FromArgb(37, 155, 230);
            return button;
        }

        private void BrowseForFolder(object sender, EventArgs e)
        {
            using (FolderBrowserDialog dialog = new FolderBrowserDialog())
            {
                dialog.Description = "Elige la carpeta donde se instalará RS Reader.";
                dialog.SelectedPath = Directory.Exists(destination.Text) ? destination.Text : Path.GetDirectoryName(destination.Text);
                dialog.ShowNewFolderButton = true;
                if (dialog.ShowDialog(this) == DialogResult.OK) destination.Text = dialog.SelectedPath;
            }
        }

        private void ShowLicense()
        {
            string text;
            using (Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(LicenseResource))
            using (StreamReader reader = new StreamReader(stream)) text = reader.ReadToEnd();
            Form dialog = new Form { Text = "Licencia GPL-2.0-only", ClientSize = new Size(700, 520), StartPosition = FormStartPosition.CenterParent, BackColor = Background, ForeColor = Foreground, Font = Font, MinimizeBox = false, MaximizeBox = false };
            TextBox licenseText = new TextBox { Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, Dock = DockStyle.Fill, BackColor = Surface, ForeColor = Foreground, Font = new Font("Consolas", 9F), Text = text };
            dialog.Controls.Add(licenseText);
            dialog.ShowDialog(this);
            dialog.Dispose();
        }

        private void InstallClicked(object sender, EventArgs e)
        {
            if (installed) { Close(); return; }
            string target;
            try { target = Path.GetFullPath(destination.Text.Trim()); }
            catch { MessageBox.Show(this, "La carpeta indicada no es válida.", "RS Reader", MessageBoxButtons.OK, MessageBoxIcon.Warning); return; }
            if (String.IsNullOrWhiteSpace(target) || target.Length < 4)
            {
                MessageBox.Show(this, "Elige una carpeta de instalación válida.", "RS Reader", MessageBoxButtons.OK, MessageBoxIcon.Warning); return;
            }
            if (Process.GetProcessesByName(Path.GetFileNameWithoutExtension(AppExe)).Any())
            {
                MessageBox.Show(this, "Cierra RS Reader antes de instalar o actualizar.", "RS Reader", MessageBoxButtons.OK, MessageBoxIcon.Information); return;
            }
            destination.Text = target;
            installButton.Enabled = false; acceptLicense.Enabled = false; progress.Visible = true; progress.Value = 0;
            status.Text = "Preparando la instalación…";
            worker.RunWorkerAsync(target);
        }

        private void ExtractPayload(object sender, DoWorkEventArgs e)
        {
            string target = (string)e.Argument;
            Directory.CreateDirectory(target);
            string root = Path.GetFullPath(target).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar) + Path.DirectorySeparatorChar;
            using (Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(PayloadResource))
            using (ZipArchive archive = new ZipArchive(stream, ZipArchiveMode.Read))
            {
                long total = Math.Max(1L, archive.Entries.Sum(item => item.Length));
                long written = 0;
                foreach (ZipArchiveEntry entry in archive.Entries)
                {
                    string relative = entry.FullName.Replace('/', Path.DirectorySeparatorChar).Replace('\\', Path.DirectorySeparatorChar);
                    string path = Path.GetFullPath(Path.Combine(root, relative));
                    if (!path.StartsWith(root, StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("El paquete incluye una ruta de archivo no válida.");
                    if (relative.Length == 0 || relative.EndsWith(Path.DirectorySeparatorChar.ToString(), StringComparison.Ordinal))
                    {
                        Directory.CreateDirectory(path);
                        continue;
                    }
                    Directory.CreateDirectory(Path.GetDirectoryName(path));
                    using (Stream input = entry.Open())
                    using (FileStream output = new FileStream(path, FileMode.Create, FileAccess.Write, FileShare.None))
                    {
                        byte[] buffer = new byte[65536];
                        int read;
                        while ((read = input.Read(buffer, 0, buffer.Length)) > 0)
                        {
                            output.Write(buffer, 0, read);
                            written += read;
                        }
                    }
                    int percent = (int)Math.Min(99L, written * 100L / total);
                    ((BackgroundWorker)sender).ReportProgress(percent);
                }
            }
            e.Result = target;
        }

        private void InstallFinished(object sender, RunWorkerCompletedEventArgs e)
        {
            if (e.Error != null)
            {
                status.Text = "No se pudo completar la instalación.";
                progress.Visible = false; acceptLicense.Enabled = true; installButton.Enabled = acceptLicense.Checked;
                MessageBox.Show(this, e.Error.GetBaseException().Message, "No se pudo instalar RS Reader", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return;
            }
            string installDir = (string)e.Result;
            string exe = Path.Combine(installDir, AppExe);
            if (!File.Exists(exe))
            {
                status.Text = "No se encontró el programa después de extraerlo.";
                progress.Visible = false; acceptLicense.Enabled = true; installButton.Enabled = acceptLicense.Checked;
                MessageBox.Show(this, "El paquete no contiene RSReader.exe.", "No se pudo instalar RS Reader", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return;
            }
            try
            {
                string uninstaller = Path.Combine(installDir, "Desinstalar RS Reader.exe");
                if (!String.Equals(Path.GetFullPath(Application.ExecutablePath), Path.GetFullPath(uninstaller), StringComparison.OrdinalIgnoreCase))
                    File.Copy(Application.ExecutablePath, uninstaller, true);
                using (Stream license = Assembly.GetExecutingAssembly().GetManifestResourceStream(LicenseResource))
                using (FileStream output = new FileStream(Path.Combine(installDir, "LICENSE.txt"), FileMode.Create, FileAccess.Write)) license.CopyTo(output);

                string menu = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.StartMenu), "Programs", "RS Reader");
                Directory.CreateDirectory(menu);
                CreateShortcut(Path.Combine(menu, "RS Reader.lnk"), exe, installDir, "Explora tarjetas e imágenes de disco de Linux desde Windows");
                CreateShortcut(Path.Combine(menu, "Desinstalar RS Reader.lnk"), uninstaller, installDir, "Desinstala RS Reader", "--uninstall");
                if (desktopShortcut.Checked)
                    CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "RS Reader.lnk"), exe, installDir, "Explora tarjetas e imágenes de disco de Linux desde Windows");
                using (RegistryKey key = Registry.CurrentUser.CreateSubKey(@"Software\Microsoft\Windows\CurrentVersion\Uninstall\RSReader"))
                {
                    key.SetValue("DisplayName", "RS Reader");
                    key.SetValue("DisplayVersion", BuildInfo.Version);
                    key.SetValue("Publisher", "RS Reader contributors");
                    key.SetValue("InstallLocation", installDir);
                    key.SetValue("DisplayIcon", exe);
                    key.SetValue("UninstallString", "\"" + uninstaller + "\" --uninstall");
                    key.SetValue("NoModify", 1, RegistryValueKind.DWord);
                    key.SetValue("NoRepair", 1, RegistryValueKind.DWord);
                }
            }
            catch (Exception ex)
            {
                status.Text = "La aplicación se extrajo, pero faltó configurar un acceso directo.";
                progress.Visible = false; acceptLicense.Enabled = true; installButton.Enabled = acceptLicense.Checked;
                MessageBox.Show(this, ex.Message, "La instalación quedó incompleta", MessageBoxButtons.OK, MessageBoxIcon.Error);
                return;
            }
            installed = true;
            status.Text = "RS Reader quedó instalado para tu usuario.";
            progress.Value = 100; progress.Visible = false;
            desktopShortcut.Enabled = false; acceptLicense.Visible = false;
            installButton.Text = "Finalizar"; installButton.Enabled = true;
        }

        protected override void OnFormClosing(FormClosingEventArgs e)
        {
            if (worker.IsBusy) { e.Cancel = true; return; }
            base.OnFormClosing(e);
        }

        protected override void OnClosed(EventArgs e)
        {
            if (installed && openAfterInstall.Checked) TryOpen(Path.Combine(destination.Text, AppExe));
            base.OnClosed(e);
        }

        private void TryOpen(string exe)
        {
            try { Process.Start(new ProcessStartInfo(exe) { WorkingDirectory = Path.GetDirectoryName(exe), UseShellExecute = true }); }
            catch (Exception ex) { MessageBox.Show("No se pudo abrir la aplicación: " + ex.Message, "RS Reader", MessageBoxButtons.OK, MessageBoxIcon.Information); }
        }
    }

    private static void CreateShortcut(string path, string target, string workingDirectory, string description, string arguments = "")
    {
        Type shellType = Type.GetTypeFromProgID("WScript.Shell");
        if (shellType == null) throw new InvalidOperationException("Windows no pudo crear los accesos directos.");
        object shell = Activator.CreateInstance(shellType);
        object shortcut = shellType.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { path });
        Type shortcutType = shortcut.GetType();
        shortcutType.InvokeMember("TargetPath", BindingFlags.SetProperty, null, shortcut, new object[] { target });
        shortcutType.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, shortcut, new object[] { workingDirectory });
        shortcutType.InvokeMember("Description", BindingFlags.SetProperty, null, shortcut, new object[] { description });
        if (!String.IsNullOrEmpty(arguments)) shortcutType.InvokeMember("Arguments", BindingFlags.SetProperty, null, shortcut, new object[] { arguments });
        shortcutType.InvokeMember("IconLocation", BindingFlags.SetProperty, null, shortcut, new object[] { target + ",0" });
        shortcutType.InvokeMember("Save", BindingFlags.InvokeMethod, null, shortcut, null);
        if (Marshal.IsComObject(shortcut)) Marshal.FinalReleaseComObject(shortcut);
        if (Marshal.IsComObject(shell)) Marshal.FinalReleaseComObject(shell);
    }

    private static int BeginUninstall()
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        string installDir = Path.GetDirectoryName(Application.ExecutablePath);
        DialogResult answer = MessageBox.Show("¿Quieres desinstalar RS Reader? Tus preferencias personales se conservarán.", "Desinstalar RS Reader", MessageBoxButtons.YesNo, MessageBoxIcon.Question);
        if (answer != DialogResult.Yes) return 0;
        string appName = Path.GetFileNameWithoutExtension(AppExe);
        foreach (Process process in Process.GetProcessesByName(appName))
        {
            try { if (String.Equals(Path.GetFullPath(process.MainModule.FileName), Path.GetFullPath(Path.Combine(installDir, AppExe)), StringComparison.OrdinalIgnoreCase)) { MessageBox.Show("Cierra RS Reader y vuelve a intentar.", "Desinstalar RS Reader", MessageBoxButtons.OK, MessageBoxIcon.Information); return 1; } }
            catch { }
        }
        string tempCopy = Path.Combine(Path.GetTempPath(), "RSReaderUninstall-" + Guid.NewGuid().ToString("N") + ".exe");
        try
        {
            File.Copy(Application.ExecutablePath, tempCopy);
            Process.Start(new ProcessStartInfo(tempCopy, "--uninstall-final \"" + installDir + "\"") { UseShellExecute = true, WindowStyle = ProcessWindowStyle.Hidden });
            return 0;
        }
        catch (Exception ex) { MessageBox.Show("No se pudo iniciar la desinstalación: " + ex.Message, "RS Reader", MessageBoxButtons.OK, MessageBoxIcon.Error); return 1; }
    }

    private static int FinishUninstall(string installDir)
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        try
        {
            string full = Path.GetFullPath(installDir).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
            string expected = Path.GetFullPath(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "RS Reader")).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
            using (RegistryKey key = Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Uninstall\RSReader"))
            {
                string registered = key == null ? null : key.GetValue("InstallLocation") as string;
                if (!String.IsNullOrWhiteSpace(registered)) expected = Path.GetFullPath(registered).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
            }
            if (!String.Equals(full, expected, StringComparison.OrdinalIgnoreCase)) throw new InvalidOperationException("La carpeta de desinstalación no coincide con la instalación registrada.");
            Registry.CurrentUser.DeleteSubKeyTree(@"Software\Microsoft\Windows\CurrentVersion\Uninstall\RSReader", false);
            string menu = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.StartMenu), "Programs", "RS Reader");
            if (Directory.Exists(menu)) Directory.Delete(menu, true);
            string desktop = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "RS Reader.lnk");
            if (File.Exists(desktop)) File.Delete(desktop);
            Directory.Delete(full, true);
            MessageBox.Show("RS Reader se desinstaló. Tus preferencias personales se conservaron.", "RS Reader", MessageBoxButtons.OK, MessageBoxIcon.Information);
            MoveFileEx(Application.ExecutablePath, null, 4);
            return 0;
        }
        catch (Exception ex)
        {
            MessageBox.Show("No se pudo completar la desinstalación: " + ex.Message, "RS Reader", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool MoveFileEx(string existing, string replacement, int flags);
}
