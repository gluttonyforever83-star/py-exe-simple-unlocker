import PyInstaller.__main__
PyInstaller.__main__.run(["--noconfirm","--onefile","--noconsole","--name","simple_unlocker","--runtime-hook","_rt_hook.py","--collect-all","customtkinter","simple_unlocker.py"])
