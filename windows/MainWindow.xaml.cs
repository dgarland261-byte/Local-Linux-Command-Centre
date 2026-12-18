using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading.Tasks;
using Windows.Storage.Pickers;
using Windows.System;

namespace Centre;

public sealed partial class MainWindow : Window
{
    private readonly DispatcherTimer timer = new() { Interval = TimeSpan.FromSeconds(1.5) };
    private readonly List<string> history = new();
    private int cursor;
    private Process? job;
    private long previousTotal, previousIdle;

    [DllImport("kernel32.dll")]
    private static extern bool GetSystemTimes(out long idle, out long kernel, out long user);

    [StructLayout(LayoutKind.Sequential)]
    private struct MemoryStatus
    {
        public uint Length, Load;
        public ulong TotalPhysical, AvailablePhysical, TotalPage, AvailablePage,
                     TotalVirtual, AvailableVirtual, ExtendedVirtual;
    }

    [DllImport("kernel32.dll")]
    private static extern bool GlobalMemoryStatusEx(ref MemoryStatus status);

    public MainWindow()
    {
        InitializeComponent();
        HostLabel.Text = "●  Windows   /   " + Environment.MachineName;
        Folder.Text = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        timer.Tick += (_, _) => Refresh();
        Closed += (_, _) => { timer.Stop(); Stop(); };
        Refresh();
        timer.Start();
    }

    private void Refresh()
    {
        if (GetSystemTimes(out long idle, out long kernel, out long user))
        {
            long total = kernel + user;
            if (total > previousTotal && previousTotal > 0)
                Cpu.Value = 100.0 * (1 - (double)(idle - previousIdle) / (total - previousTotal));
            previousIdle = idle;
            previousTotal = total;
            CpuValue.Text = $"{Cpu.Value:F0}%";
        }
        var memory = new MemoryStatus { Length = (uint)Marshal.SizeOf<MemoryStatus>() };
        if (GlobalMemoryStatusEx(ref memory))
        {
            Memory.Value = memory.Load;
            MemoryValue.Text = $"{memory.Load}%";
        }
        var drive = new DriveInfo(Path.GetPathRoot(Environment.SystemDirectory)!);
        Disk.Value = 100.0 * (1 - (double)drive.TotalFreeSpace / drive.TotalSize);
        DiskValue.Text = $"{Disk.Value:F0}%";
    }

    private async void Choose(object sender, RoutedEventArgs e)
    {
        var picker = new FolderPicker();
        picker.FileTypeFilter.Add("*");
        WinRT.Interop.InitializeWithWindow.Initialize(picker, WinRT.Interop.WindowNative.GetWindowHandle(this));
        var folder = await picker.PickSingleFolderAsync();
        if (folder != null) Folder.Text = folder.Path;
    }

    private void LoadCommand(string command)
    {
        Input.Text = command;
        Input.Focus(FocusState.Programmatic);
        Input.SelectionStart = command.Length;
    }

    private void Preset(object sender, RoutedEventArgs e) => LoadCommand((string)((Button)sender).Tag);
    private void Clear(object sender, RoutedEventArgs e) => Output.Text = "";

    private void HandleKey(object sender, KeyRoutedEventArgs e)
    {
        if (e.Key == VirtualKey.Enter) Run();
        else if (e.Key is VirtualKey.Up or VirtualKey.Down)
        {
            cursor = Math.Clamp(cursor + (e.Key == VirtualKey.Up ? -1 : 1), 0, history.Count);
            LoadCommand(cursor == history.Count ? "" : history[cursor]);
        }
        else return;
        e.Handled = true;
    }

    private void Toggle(object sender, RoutedEventArgs e)
    {
        if (job == null) Run();
        else Stop();
    }

    private void Stop()
    {
        try { if (job is { HasExited: false }) job.Kill(entireProcessTree: true); }
        catch (InvalidOperationException) { }
        catch (System.ComponentModel.Win32Exception ex) { Append(ex.Message); }
    }

    private void Append(string text)
    {
        string log = Output.Text + text;
        Output.Text = log.Length > 200000 ? log[^200000..] : log;
        Log.UpdateLayout();
        Log.ChangeView(null, Log.ScrollableHeight, null, true);
    }

    private async Task Pump(StreamReader reader)
    {
        var buffer = new char[16384];
        int count;
        while ((count = await reader.ReadAsync(buffer.AsMemory())) > 0)
        {
            Append(new string(buffer, 0, count));
            await Task.Delay(20);
        }
    }

    private async void Run()
    {
        string command = Input.Text;
        if (job != null || string.IsNullOrWhiteSpace(command)) return;
        var info = new ProcessStartInfo
        {
            FileName = Path.Combine(Environment.SystemDirectory, @"WindowsPowerShell\v1.0\powershell.exe"),
            WorkingDirectory = Folder.Text,
            UseShellExecute = false, CreateNoWindow = true,
            RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true,
            StandardOutputEncoding = Encoding.UTF8, StandardErrorEncoding = Encoding.UTF8
        };
        foreach (var arg in new[] { "-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
            "[Console]::OutputEncoding = [Text.Encoding]::UTF8; " + command })
            info.ArgumentList.Add(arg);
        try
        {
            using var process = Process.Start(info) ?? throw new InvalidOperationException("Cannot start PowerShell");
            job = process;
            process.StandardInput.Close();
            Status.Text = "Running";
            ActionButton.Content = "Stop";
            Append($"\nPS {Folder.Text}> {command}\n");
            history.Add(command);
            if (history.Count > 100) history.RemoveAt(0);
            cursor = history.Count;
            LoadCommand("");
            await Task.WhenAll(Pump(process.StandardOutput), Pump(process.StandardError), process.WaitForExitAsync());
            Status.Text = $"Exit {process.ExitCode}";
        }
        catch (Exception ex)
        {
            Append("\n" + ex.Message);
            Status.Text = "Failed";
        }
        finally
        {
            job = null;
            ActionButton.Content = "Run  ↵";
        }
    }
}
