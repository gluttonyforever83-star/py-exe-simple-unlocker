#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Simple Unlocker — разблокировка загрузчика Android в один клик.

Только официальные команды fastboot (flashing unlock / oem unlock).
Это НЕ обход анти-фрод защиты Mi Unlock и подобных сервисов — если производитель
требует отдельную заявку и время ожидания, этот инструмент не поможет это обойти.

Установка:  pip install customtkinter
Запуск:     python simple_unlocker.py
"""

import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

try:
    import customtkinter as ctk
except ImportError:
    print("Не хватает библиотеки customtkinter.\nУстановите:  pip install customtkinter")
    sys.exit(1)

IS_WIN = os.name == "nt"
NOWIN = 0x08000000 if IS_WIN else 0
HERE = Path(__file__).resolve().parent

BG, PANEL, PANEL2, BORDER = "#0b0d12", "#12151c", "#181c25", "#242a36"
TXT, MUTE, ACC, ACC_D = "#e6e9f0", "#7d8596", "#7c8cff", "#4f5bd5"
GRN, YEL, RED = "#4ade80", "#fbbf24", "#f87171"

WARNING_SHORT = ("Разблокировка СОТРЁТ все данные на телефоне и может нарушить гарантию. "
                 "Ни разработчик, ни ИИ не отвечают за потерю данных или риск «окирпичить» устройство. "
                 "Основной телефон разблокировать не советуется.")


def decode(b):
    for enc in ("utf-8", "cp866" if IS_WIN else "latin-1"):
        try:
            return b.decode(enc)
        except Exception:
            pass
    return b.decode("utf-8", "replace")


def find_tool(name):
    local = HERE / "platform-tools" / (name + (".exe" if IS_WIN else ""))
    if local.exists():
        return str(local)
    return shutil.which(name)


def run(cmd, timeout=20):
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL,
                           creationflags=NOWIN)
        return p.returncode, (decode(p.stdout) + decode(p.stderr)).strip()
    except subprocess.TimeoutExpired:
        return -1, "[таймаут]"
    except FileNotFoundError:
        return 127, "Команда не найдена."
    except Exception as e:
        return -1, "Ошибка: %s" % e


class Modal(ctk.CTkToplevel):
    def __init__(self, parent, title, text, ok_text="Выполнить", cancel_text="Отмена"):
        super().__init__(parent)
        self.result = False
        self.title(title)
        self.configure(fg_color=PANEL)
        self.resizable(False, False)
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        ctk.CTkLabel(self, text="⚠  " + title, font=ctk.CTkFont(size=16, weight="bold"), text_color=RED,
                     anchor="w").pack(fill="x", padx=24, pady=(22, 8))
        ctk.CTkLabel(self, text=text, wraplength=460, justify="left", anchor="w", text_color=TXT,
                     font=ctk.CTkFont(size=13)).pack(fill="x", padx=24, pady=(0, 18))
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(0, 22))
        ctk.CTkButton(row, text=cancel_text, width=120, fg_color=PANEL2, hover_color=BORDER,
                      command=self._cancel).pack(side="right", padx=(10, 0))
        ctk.CTkButton(row, text=ok_text, width=140, fg_color="#c0392b", hover_color="#e74c3c",
                      command=self._ok).pack(side="right")
        self.update_idletasks()
        w, h = max(self.winfo_reqwidth(), 520), self.winfo_reqheight()
        try:
            x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
            y = parent.winfo_rooty() + (parent.winfo_height() - h) // 2
        except Exception:
            x, y = 240, 240
        self.geometry("%dx%d+%d+%d" % (w, h, max(x, 0), max(y, 0)))
        self.after(80, self._grab)

    def _grab(self):
        try:
            self.grab_set(); self.focus_force()
        except Exception:
            pass

    def _ok(self):
        self.result = True
        self.destroy()

    def _cancel(self):
        self.destroy()

    def show(self):
        self.wait_window(self)
        return self.result


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title("Simple Unlocker")
        self.geometry("560x560")
        self.minsize(500, 500)
        self.configure(fg_color=BG)
        self.f_ui = ctk.CTkFont(size=13)
        self.f_bold = ctk.CTkFont(size=15, weight="bold")
        self.f_mono = ctk.CTkFont(family="Consolas" if IS_WIN else "Menlo", size=12)

        ctk.CTkLabel(self, text="⚡ Simple Unlocker", font=ctk.CTkFont(size=22, weight="bold"), text_color=TXT,
                     anchor="w").pack(fill="x", padx=24, pady=(22, 2))
        ctk.CTkLabel(self, text="Разблокировка загрузчика одной кнопкой: официальные команды fastboot. "
                                "Это НЕ обход анти-фрод защиты Mi Unlock и подобных сервисов — если производитель "
                                "требует отдельную заявку и время ожидания, этот инструмент не поможет.",
                     wraplength=500, justify="left", text_color=MUTE, font=self.f_ui
                     ).pack(fill="x", padx=24, pady=(0, 14))

        self.status = ctk.CTkLabel(self, text="Подключите телефон и нажмите «Проверить устройство».",
                                   text_color=TXT, font=self.f_ui, anchor="w", wraplength=500)
        self.status.pack(fill="x", padx=24, pady=(0, 8))

        ctk.CTkButton(self, text="🔎 Проверить устройство", height=40, corner_radius=10, fg_color=PANEL2,
                      hover_color=BORDER, font=self.f_ui, command=self.check_device).pack(fill="x", padx=24, pady=4)
        self.btn_go = ctk.CTkButton(self, text="🔓 Разблокировать (1 клик)", height=48, corner_radius=12,
                                    fg_color="#c0392b", hover_color="#e74c3c", font=self.f_bold,
                                    command=self.unlock, state="disabled")
        self.btn_go.pack(fill="x", padx=24, pady=(10, 8))

        self.log = ctk.CTkTextbox(self, fg_color="#07090d", text_color="#c9d1d9", corner_radius=12,
                                  border_width=1, border_color=BORDER, font=self.f_mono, wrap="word")
        self.log.pack(fill="both", expand=True, padx=24, pady=(6, 20))
        self.log.configure(state="disabled")

    def wlog(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def check_device(self):
        adb, fb = find_tool("adb"), find_tool("fastboot")
        if not adb or not fb:
            self.status.configure(text="❌ adb/fastboot не найдены. Положите папку platform-tools рядом с "
                                        "программой или добавьте её в PATH.", text_color=RED)
            return
        self.wlog("Перезагружаю телефон в fastboot…")
        run([adb, "reboot", "bootloader"], 15)
        time.sleep(3)
        code, out = run([fb, "devices"], 10)
        if not out.strip():
            self.status.configure(text="❌ Устройство не видно в fastboot. Проверьте кабель и драйвер USB.",
                                  text_color=RED)
            self.btn_go.configure(state="disabled")
            return
        _, info = run([fb, "getvar", "unlocked"], 10)
        self.wlog(info)
        if re.search(r"unlocked:\s*yes", info, re.I):
            self.status.configure(text="✅ Загрузчик уже разблокирован.", text_color=GRN)
            self.btn_go.configure(state="disabled")
        else:
            self.status.configure(text="🔒 Загрузчик заблокирован. Можно нажимать «Разблокировать».",
                                  text_color=YEL)
            self.btn_go.configure(state="normal")

    def unlock(self):
        if not Modal(self, "Подтвердите разблокировку", WARNING_SHORT, "Разблокировать", "Отмена").show():
            return
        fb = find_tool("fastboot")
        self.btn_go.configure(state="disabled", text="Выполняю…")
        self.wlog("$ fastboot flashing unlock")
        code, out = run([fb, "flashing", "unlock"], 20)
        self.wlog(out)
        if code != 0:
            self.wlog("$ fastboot oem unlock (запасной вариант)")
            code, out = run([fb, "oem", "unlock"], 20)
            self.wlog(out)
        if code == 0:
            self.status.configure(text="✅ Команда отправлена. Подтвердите на экране телефона кнопками громкости.",
                                  text_color=GRN)
        else:
            self.status.configure(text="❌ Не получилось. Смотрите журнал ниже.", text_color=RED)
        self.btn_go.configure(state="normal", text="🔓 Разблокировать (1 клик)")


if __name__ == "__main__":
    App().mainloop()
