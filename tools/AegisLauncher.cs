using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

internal static class AegisLauncher
{
    private const string Caption = "A.E.G.I.S. · LAN Share";

    [STAThread]
    private static void Main()
    {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string python = Path.Combine(root, @"runtime\pythonw.exe");
        string app = Path.Combine(root, "lan_share_app.pyw");

        if (!File.Exists(python) || !File.Exists(app))
        {
            MessageBox.Show(
                "本程序需要随包的 runtime 目录。请重新解压完整的 AEGIS-LAN-Share.zip。\r\n\r\n" +
                "This program needs the bundled runtime folder.\r\n" +
                "Please extract the complete AEGIS-LAN-Share.zip again.",
                Caption,
                MessageBoxButtons.OK,
                MessageBoxIcon.Error);
            return;
        }

        try
        {
            ProcessStartInfo startInfo = new ProcessStartInfo();
            startInfo.FileName = python;
            startInfo.Arguments = "\"" + app + "\"";
            startInfo.WorkingDirectory = root;
            startInfo.UseShellExecute = false;
            startInfo.CreateNoWindow = true;
            startInfo.EnvironmentVariables.Remove("PYTHONHOME");
            startInfo.EnvironmentVariables.Remove("PYTHONPATH");
            startInfo.EnvironmentVariables.Remove("PYTHONSTARTUP");
            Process.Start(startInfo);
        }
        catch (Exception error)
        {
            MessageBox.Show(
                "启动失败：" + error.Message + "\r\n\r\nStartup failed.",
                Caption,
                MessageBoxButtons.OK,
                MessageBoxIcon.Error);
        }
    }
}