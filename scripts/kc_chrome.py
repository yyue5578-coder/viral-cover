"""跨平台查找可用的无头 Chrome / Edge / Playwright，并提供截图与导出 DOM 两个调用。"""
import glob
import os
import shutil
import subprocess
import sys


def chrome_cmd():
    env_bin = os.environ.get('VIRAL_COVER_CHROME')
    if env_bin and os.path.exists(env_bin):
        return [env_bin, '--headless=new']

    if sys.platform == 'darwin':
        shells = sorted(glob.glob(os.path.expanduser(
            '~/Library/Caches/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell')))
        if shells:
            return [shells[-1], '--headless']
        for app in (
            '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
            '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
            '/Applications/Chromium.app/Contents/MacOS/Chromium',
        ):
            if os.path.exists(app):
                return [app, '--headless=new']
    elif sys.platform == 'win32':
        local = os.environ.get('LOCALAPPDATA', '')
        pf = os.environ.get('PROGRAMFILES', r'C:\Program Files')
        pf86 = os.environ.get('PROGRAMFILES(X86)', r'C:\Program Files (x86)')
        shells = sorted(glob.glob(os.path.join(
            local, 'ms-playwright', 'chromium_headless_shell-*', '*', 'chrome-headless-shell.exe')))
        if shells:
            return [shells[-1], '--headless']
        for app in (
            os.path.join(pf, 'Google', 'Chrome', 'Application', 'chrome.exe'),
            os.path.join(pf86, 'Google', 'Chrome', 'Application', 'chrome.exe'),
            os.path.join(local, 'Google', 'Chrome', 'Application', 'chrome.exe'),
            os.path.join(pf, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
            os.path.join(pf86, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
        ):
            if os.path.exists(app):
                return [app, '--headless=new']
    else:
        for name in ('google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge'):
            found = shutil.which(name)
            if found:
                return [found, '--headless=new']

    sys.exit(
        '找不到无头 Chrome / Edge：请安装 Google Chrome 或 Microsoft Edge，'
        '或通过环境变量 VIRAL_COVER_CHROME 指定浏览器可执行文件路径。'
    )


def _run(extra, w, h, dpr=2, timeout=120):
    cmd = chrome_cmd() + [
        '--disable-gpu',
        '--hide-scrollbars',
        '--allow-file-access-from-files',
        '--virtual-time-budget=10000',
        f'--window-size={w},{h}',
        f'--force-device-scale-factor={dpr}',
    ] + extra
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def _file_uri(path):
    import pathlib
    return pathlib.Path(os.path.abspath(path)).as_uri()


def screenshot(html_path, png_path, w, h, dpr=2):
    r = _run([f'--screenshot={os.path.abspath(png_path)}', _file_uri(html_path)], w, h, dpr=dpr)
    if not os.path.exists(png_path):
        sys.exit('无头浏览器截图失败：' + (r.stderr or r.stdout)[-800:])


def dump_dom(html_path, w, h):
    return _run(['--dump-dom', _file_uri(html_path)], w, h, dpr=1).stdout
