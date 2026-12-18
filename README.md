# Local Command Centre

Run local commands alongside live CPU, memory and disk meters. The Linux desktop uses Python and Tk. The Windows desktop uses C#, WinUI 3 and Windows PowerShell.

## Linux

Use a Linux desktop with Python 3.10+, Tk, Bash and procfs. On Debian or Ubuntu, install the desktop dependencies with `sudo apt install python3-tk procps`.

From the repository root run `python3 centre.py`. Run the desktop tests with `python3 -m unittest -v`, or use `xvfb-run -a python3 -m unittest -v` on a headless machine with Xvfb and xauth.

## Windows x64

Use Windows 10 version 2004 or later, the .NET 8 SDK and Visual Studio 2022 with Windows App SDK C# tooling and the Windows 11 SDK. From the repository root in PowerShell run

```powershell
dotnet publish windows/Centre.csproj -c Release -p:Platform=x64 -o publish
.\publish\Centre.exe
```

Keep the entire publish directory together. The Desktop GitHub Actions workflow also produces a self-contained Windows artifact after a successful build.

To smoke-test Windows, choose Files, verify the command appears before running it, then press Enter. Check that the selected folder's files appear. Run `Start-Sleep 30`, click Stop and verify you can run another command. Check the meters refresh and Up recalls the previous command.

## Using the console

- Select a shortcut to edit its command. Press Enter or Run to execute it with your current account's permissions. Review commands before running them.
- Click the folder path to change the working directory for future commands. Each run starts a fresh noninteractive shell. Shell variables and directory changes expire when it exits.
- Use Up and Down for the last 100 commands. Clear erases visible output. Closing the app discards session history. Avoid typing secrets.
- Stop forcibly terminates the running process group or tree. Detached processes may survive. Interactive programs and password prompts require a terminal.
