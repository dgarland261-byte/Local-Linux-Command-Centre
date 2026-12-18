"""Local Command Centre for Linux."""
import codecs
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import tkinter as tk
from tkinter import filedialog

BG, PANEL, INK = "#10131c", "#1c2231", "#090d15"
WHITE, DIM, MINT = "#eff3ff", "#abb7cf", "#64ecc1"
MONO = ("DejaVu Sans Mono", 11)


def cpu_ticks():
    fields = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
    return sum(fields), fields[3] + fields[4]


def sample(previous):
    total, idle = cpu_ticks()
    cpu = 1 - (idle - previous[1]) / max(1, total - previous[0])
    mem = {line.split(":")[0]: int(line.split()[1])
           for line in Path("/proc/meminfo").read_text().splitlines()}
    disk = shutil.disk_usage("/")
    return (total, idle), (cpu, 1 - mem["MemAvailable"] / mem["MemTotal"],
                           disk.used / disk.total)


def button(parent, text, action, color=PANEL):
    return tk.Button(parent, text=text, command=action, bg=color,
                     fg=INK if color == MINT else WHITE, relief="flat", bd=0,
                     activebackground="#36445e", activeforeground=WHITE,
                     padx=15, pady=9, cursor="hand2", font=("DejaVu Sans", 10))


def label(parent, text, size=10, color=DIM):
    return tk.Label(parent, text=text, bg=parent["bg"], fg=color,
                    font=("DejaVu Sans", size, "bold"))


class Centre(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Local Command Centre")
        self.geometry("1000x700")
        self.minsize(800, 560)
        self.configure(bg=BG, padx=26, pady=22)
        self.cwd = os.getcwd()
        self.job = None
        self.history = []
        self.index = 0
        self.protocol("WM_DELETE_WINDOW", self.close)

        head = tk.Frame(self, bg=BG)
        head.pack(fill="x")
        label(head, ">_", 19, MINT).pack(side="left")
        label(head, " Command Centre", 19, WHITE).pack(side="left")
        label(head, "●  Linux   /   " + platform.node()[:32], 10, MINT).pack(side="right")

        cards = tk.Frame(self, bg=BG)
        cards.pack(fill="x", pady=20)
        self.meters = []
        for i, (name, color) in enumerate(zip(("CPU", "Memory", "Root disk"),
                                               (MINT, "#a99aff", "#ffba78"))):
            cards.columnconfigure(i, weight=1, uniform="meter")
            card = tk.Frame(cards, bg=PANEL, padx=17, pady=14)
            card.grid(row=0, column=i, sticky="ew", padx=(0 if not i else 12, 0))
            bar = tk.Frame(card, bg="#343c50", height=5)
            bar.pack(side="bottom", fill="x", pady=(12, 0))
            label(card, name).pack(side="left")
            value = label(card, "—", 16, color)
            value.pack(side="right")
            self.meters.append((value, tk.Frame(bar, bg=color)))
        self.previous = cpu_ticks()
        self.after(500, self.refresh)

        shortcuts = tk.Frame(self, bg=BG)
        shortcuts.pack(fill="x")
        label(shortcuts, "QUICK COMMANDS", 9).pack(side="left", padx=(0, 16))
        for name, cmd in [("System", "uname -a"), ("Processes", "ps aux --sort=-%cpu | head"),
                          ("Storage", "df -h"), ("Files", "ls -lah"), ("Uptime", "uptime")]:
            button(shortcuts, name, lambda c=cmd: self.load(c)).pack(side="left", padx=3)

        tools = tk.Frame(self, bg=BG)
        tools.pack(fill="x", pady=(16, 6))
        label(tools, "Bash", 12, WHITE).pack(side="left")
        self.status = label(tools, "Ready", 10, MINT)
        self.status.pack(side="left", padx=16)
        button(tools, "Clear", self.clear, BG).pack(side="right")
        self.folder = button(tools, self.cwd, self.choose, BG)
        self.folder.configure(width=38, anchor="e")
        self.folder.pack(side="right")

        row = tk.Frame(self, bg=PANEL, padx=8, pady=8)
        row.pack(side="bottom", fill="x", pady=(12, 0))
        label(row, " $ ", 15, MINT).pack(side="left")
        self.action = button(row, "  Run  ↵ ", self.toggle, MINT)
        self.action.pack(side="right")
        self.entry = tk.Entry(row, bg=PANEL, fg=WHITE, insertbackground=MINT, bd=0, font=MONO)
        self.entry.pack(side="left", fill="x", expand=True, padx=8)
        self.entry.bind("<Return>", lambda _: self.run())
        self.entry.bind("<Up>", lambda _: self.recall(-1))
        self.entry.bind("<Down>", lambda _: self.recall(1))
        self.entry.focus_set()

        self.out = tk.Text(self, bg=INK, fg=WHITE, font=MONO, padx=18, pady=15,
                           wrap="char", bd=0, state="disabled", height=5, spacing3=3)
        self.out.pack(fill="both", expand=True)
        self.out.tag_configure("prompt", foreground=MINT)
        self.write("Choose a quick command or type below.  ↑ ↓  browse session history.\n")
        self.load("uname -a")

    def refresh(self):
        self.previous, values = sample(self.previous)
        for (label_widget, fill), fraction in zip(self.meters, values):
            fraction = min(1, max(0, fraction))
            label_widget.configure(text=f"{fraction:.0%}")
            fill.place(relwidth=fraction, relheight=1)
        self.after(1500, self.refresh)

    def choose(self):
        path = filedialog.askdirectory(initialdir=self.cwd)
        if path:
            self.cwd = path
            self.folder.configure(text=path)

    def load(self, command):
        self.entry.delete(0, "end")
        self.entry.insert(0, command)
        self.entry.xview_moveto(1)
        self.entry.focus_set()

    def recall(self, delta):
        self.index = max(0, min(len(self.history), self.index + delta))
        self.load(self.history[self.index] if self.index < len(self.history) else "")
        return "break"

    def clear(self):
        self.out.configure(state="normal")
        self.out.delete("1.0", "end")
        self.out.configure(state="disabled")

    def write(self, text, tag=""):
        self.out.configure(state="normal")
        self.out.insert("end", text, tag)
        self.out.delete("1.0", "end-200001c")
        self.out.see("end")
        self.out.configure(state="disabled")

    def toggle(self):
        if self.job:
            self.stop()
        else:
            self.run()

    def run(self):
        cmd = self.entry.get()
        if self.job or not cmd.strip():
            return
        try:
            self.job = subprocess.Popen(["/bin/bash", "-c", cmd], cwd=self.cwd,
                                        start_new_session=True, stdin=subprocess.DEVNULL,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        except OSError as error:
            self.write(f"{error}\n")
            return
        os.set_blocking(self.job.stdout.fileno(), False)
        self.decoder = codecs.getincrementaldecoder("utf8")("replace")
        self.history = self.history[-99:] + [cmd]
        self.index = len(self.history)
        self.load("")
        self.write(f"\n{self.cwd} $ {cmd}\n", "prompt")
        self.action.configure(text="  Stop  ")
        self.status.configure(text="Running")
        self.pump()

    def pump(self):
        data = self.job.stdout.read(32768)
        if data:
            self.write(self.decoder.decode(data))
        if data or self.job.poll() is None:
            self.after(25, self.pump)
            return
        self.write(self.decoder.decode(b"", final=True))
        self.job.stdout.close()
        self.status.configure(text=f"Exit {self.job.returncode}")
        self.job = None
        self.action.configure(text="  Run  ↵ ")

    def stop(self):
        if self.job and self.job.poll() is None:
            try:
                os.killpg(self.job.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    def close(self):
        self.stop()
        self.destroy()


if __name__ == "__main__":
    Centre().mainloop()
