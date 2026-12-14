using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
using System.Windows.Forms;
using System.Reflection;

[assembly: AssemblyTitle("AccuUp Price Finder")]
[assembly: AssemblyProduct("AccuUp Price Finder")]
[assembly: AssemblyDescription("AccuUp local dashboard launcher")]
[assembly: AssemblyVersion("1.0.0.0")]

internal static class Launcher
{
    const string Title = "AccuUp Price Finder";

    [STAThread]
    static int Main()
    {
        Application.EnableVisualStyles();
        bool first;
        using (var gate = new Mutex(true, @"Local\AccuUpLauncher", out first))
        {
            if (!first) return 0;
            try
            {
                string folder = AppDomain.CurrentDomain.BaseDirectory;
                string python = Path.Combine(Environment.GetFolderPath(
                    Environment.SpecialFolder.LocalApplicationData),
                    @"AccuUp\venv\Scripts\pythonw.exe");
                string script = Path.Combine(folder, "app.py");
                if (!File.Exists(script))
                    throw new InvalidOperationException("Keep this launcher in the AccuUp project folder beside app.py.");
                if (!File.Exists(python))
                    throw new InvalidOperationException("AccuUp needs its local Python environment. Run Start.cmd once from the project folder to set it up.");
                var start = new ProcessStartInfo(python, "-E -s \"" + script + "\"")
                {
                    WorkingDirectory = folder,
                    CreateNoWindow = true,
                    UseShellExecute = false
                };
                using (Process server = Process.Start(start))
                {
                    if (server == null || (server.WaitForExit(6000) && server.ExitCode != 0))
                        throw new InvalidOperationException("The dashboard could not start. Check that port 17462 is free and run Start.cmd to check dependencies.");
                }
                return 0;
            }
            catch (Exception error)
            {
                MessageBox.Show(error.Message, Title, MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return 1;
            }
        }
    }
}
