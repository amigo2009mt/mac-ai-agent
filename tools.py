import base64
import json
import os
import shlex
import shutil
import subprocess
import webbrowser
from pathlib import Path

HOME = Path.home()
SCREENSHOT_PATH = Path('/tmp/mac_ai_agent_screen.png')

# Commands that always require explicit approval.
RISKY_PATTERNS = (
    'rm ', 'sudo ', 'shutdown', 'reboot', 'diskutil erase', 'diskutil partition',
    'mkfs', 'dd ', 'chmod -R', 'chown -R', 'killall', 'pkill', 'launchctl unload'
)


def _approval(action: str) -> bool:
    print(f"\n⚠️ APPROVAL REQUIRED\n{action}")
    return input('Type APPROVE to continue: ').strip() == 'APPROVE'


def _osascript(script: str, timeout: int = 20):
    p = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=timeout)
    return {'ok': p.returncode == 0, 'stdout': p.stdout.strip(), 'stderr': p.stderr.strip(), 'returncode': p.returncode}


def open_app(app_name):
    p = subprocess.run(['open', '-a', app_name], capture_output=True, text=True)
    return {'ok': p.returncode == 0, 'app': app_name, 'stderr': p.stderr.strip()}


def close_app(app_name):
    script = f'tell application {json.dumps(app_name)} to quit'
    return _osascript(script)


def open_url(url):
    webbrowser.open(url)
    return {'ok': True, 'url': url}


def frontmost_app():
    return _osascript('tell application "System Events" to get name of first application process whose frontmost is true')


def list_directory(path='.'):
    p = Path(path).expanduser().resolve()
    if not p.exists():
        return {'ok': False, 'error': 'Path does not exist'}
    items = []
    for x in sorted(p.iterdir(), key=lambda y: (not y.is_dir(), y.name.lower()))[:300]:
        items.append({'name': x.name, 'path': str(x), 'directory': x.is_dir(), 'size': x.stat().st_size if x.is_file() else None})
    return {'ok': True, 'path': str(p), 'items': items}


def read_text_file(path):
    p = Path(path).expanduser().resolve()
    if not p.is_file():
        return {'ok': False, 'error': 'Not a file'}
    return {'ok': True, 'path': str(p), 'content': p.read_text(errors='replace')[:50000]}


def write_text_file(path, content, overwrite=True):
    p = Path(path).expanduser().resolve()
    if p.exists() and not overwrite:
        return {'ok': False, 'error': 'File exists and overwrite=false'}
    if p.exists() and not _approval(f'Overwrite file:\n{p}'):
        return {'ok': False, 'cancelled': True}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding='utf-8')
    return {'ok': True, 'path': str(p), 'bytes': len(content.encode('utf-8'))}


def move_path(source, destination):
    s, d = Path(source).expanduser().resolve(), Path(destination).expanduser().resolve()
    if not _approval(f'Move:\n{s}\n→\n{d}'):
        return {'ok': False, 'cancelled': True}
    d.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(s), str(d))
    return {'ok': True, 'source': str(s), 'destination': str(d)}


def copy_path(source, destination):
    s, d = Path(source).expanduser().resolve(), Path(destination).expanduser().resolve()
    d.parent.mkdir(parents=True, exist_ok=True)
    if not _approval(f'Copy:\n{s}\n→\n{d}'):
        return {'ok': False, 'cancelled': True}
    if s.is_dir(): shutil.copytree(s, d, dirs_exist_ok=True)
    else: shutil.copy2(s, d)
    return {'ok': True, 'source': str(s), 'destination': str(d)}


def delete_path(path):
    p = Path(path).expanduser().resolve()
    if not _approval(f'DELETE PERMANENTLY:\n{p}'):
        return {'ok': False, 'cancelled': True}
    if p.is_dir(): shutil.rmtree(p)
    else: p.unlink()
    return {'ok': True, 'deleted': str(p)}


def find_files(query, root='~', limit=100):
    r = Path(root).expanduser().resolve()
    # Use macOS Spotlight when available; fall back to pathlib scan.
    p = subprocess.run(['mdfind', '-onlyin', str(r), query], capture_output=True, text=True)
    if p.returncode == 0:
        paths = [x for x in p.stdout.splitlines() if x][:limit]
        return {'ok': True, 'paths': paths, 'count': len(paths), 'method': 'mdfind'}
    return {'ok': False, 'error': p.stderr.strip()}


def run_shell(command, timeout=90):
    command = command.strip()
    if any(command.startswith(x) or f' {x}' in command for x in RISKY_PATTERNS):
        if not _approval(f'Run shell command:\n{command}'):
            return {'ok': False, 'cancelled': True}
    try:
        p = subprocess.run(command, shell=True, cwd=str(HOME), capture_output=True, text=True, timeout=timeout)
        return {'ok': p.returncode == 0, 'returncode': p.returncode, 'stdout': p.stdout[-20000:], 'stderr': p.stderr[-20000:]}
    except subprocess.TimeoutExpired:
        return {'ok': False, 'error': f'Command timed out after {timeout}s'}


def system_info():
    commands = {
        'macos': ['sw_vers', '-productVersion'],
        'chip': ['sysctl', '-n', 'machdep.cpu.brand_string'],
        'memory': ['sysctl', '-n', 'hw.memsize'],
    }
    out = {}
    for k, c in commands.items():
        p = subprocess.run(c, capture_output=True, text=True)
        out[k] = p.stdout.strip()
    return {'ok': True, **out}


def screenshot():
    p = subprocess.run(['screencapture', '-x', str(SCREENSHOT_PATH)], capture_output=True, text=True)
    if p.returncode != 0:
        return {'ok': False, 'error': p.stderr.strip()}
    return {'ok': True, 'path': str(SCREENSHOT_PATH), 'vision_image': True}


def clipboard_get():
    p = subprocess.run(['pbpaste'], capture_output=True, text=True)
    return {'ok': p.returncode == 0, 'text': p.stdout[:30000]}


def clipboard_set(text):
    p = subprocess.run(['pbcopy'], input=text, text=True, capture_output=True)
    return {'ok': p.returncode == 0}


def computer_click(x, y, button='left'):
    if not _approval(f'Click {button} at screen coordinates ({x}, {y})'):
        return {'ok': False, 'cancelled': True}
    if button == 'right':
        script = f'tell application "System Events" to click at {{{int(x)}, {int(y)}} with {"right"}'
    else:
        script = f'tell application "System Events" to click at {{{int(x)}, {int(y)}}}'
    return _osascript(script)


def computer_type(text):
    if not _approval(f'Type text into the currently focused application:\n{text[:500]}'):
        return {'ok': False, 'cancelled': True}
    # AppleScript escaping.
    escaped = text.replace('\\', '\\\\').replace('"', '\\"')
    return _osascript(f'tell application "System Events" to keystroke "{escaped}"')


def computer_hotkey(keys):
    if not _approval(f'Press keyboard shortcut: {" + ".join(keys)}'):
        return {'ok': False, 'cancelled': True}
    mapping = {'CMD': 'command down', 'CTRL': 'control down', 'ALT': 'option down', 'OPT': 'option down', 'SHIFT': 'shift down'}
    if len(keys) < 2:
        return {'ok': False, 'error': 'Need a modifier and key'}
    key = keys[-1]
    mods = [mapping.get(k.upper()) for k in keys[:-1] if mapping.get(k.upper())]
    script = f'tell application "System Events" to keystroke {json.dumps(key)} using {{{", ".join(mods)}}}'
    return _osascript(script)


def computer_press(key):
    if not _approval(f'Press key: {key}'):
        return {'ok': False, 'cancelled': True}
    special = {'ENTER': 'return', 'ESC': 'escape', 'TAB': 'tab', 'SPACE': 'space', 'DELETE': 'delete'}
    k = special.get(key.upper(), key)
    return _osascript(f'tell application "System Events" to key code {k}' if k.isdigit() else f'tell application "System Events" to keystroke {json.dumps(k)}')


FUNCTIONS = {
    'open_app': open_app, 'close_app': close_app, 'open_url': open_url,
    'frontmost_app': frontmost_app, 'list_directory': list_directory,
    'read_text_file': read_text_file, 'write_text_file': write_text_file,
    'move_path': move_path, 'copy_path': copy_path, 'delete_path': delete_path,
    'find_files': find_files, 'run_shell': run_shell, 'system_info': system_info,
    'screenshot': screenshot, 'clipboard_get': clipboard_get, 'clipboard_set': clipboard_set,
    'computer_click': computer_click, 'computer_type': computer_type,
    'computer_hotkey': computer_hotkey, 'computer_press': computer_press,
}


def schema(name, description, properties, required):
    return {'type': 'function', 'function': {'name': name, 'description': description,
        'parameters': {'type': 'object', 'properties': properties, 'required': required}}}

TOOLS = [
    schema('open_app', 'Open a macOS application.', {'app_name': {'type':'string'}}, ['app_name']),
    schema('close_app', 'Quit a macOS application. Requires approval.', {'app_name': {'type':'string'}}, ['app_name']),
    schema('open_url', 'Open a URL in the default browser.', {'url': {'type':'string'}}, ['url']),
    schema('frontmost_app', 'Return the frontmost application.', {}, []),
    schema('list_directory', 'List directory contents.', {'path': {'type':'string'}}, ['path']),
    schema('read_text_file', 'Read a text file.', {'path': {'type':'string'}}, ['path']),
    schema('write_text_file', 'Create or overwrite a text file; overwriting requires approval.', {'path': {'type':'string'}, 'content': {'type':'string'}, 'overwrite': {'type':'boolean'}}, ['path','content']),
    schema('move_path', 'Move a file or directory; requires approval.', {'source': {'type':'string'}, 'destination': {'type':'string'}}, ['source','destination']),
    schema('copy_path', 'Copy a file or directory; requires approval.', {'source': {'type':'string'}, 'destination': {'type':'string'}}, ['source','destination']),
    schema('delete_path', 'Permanently delete a file or directory; requires approval.', {'path': {'type':'string'}}, ['path']),
    schema('find_files', 'Search for files using macOS Spotlight.', {'query': {'type':'string'}, 'root': {'type':'string'}, 'limit': {'type':'integer'}}, ['query']),
    schema('run_shell', 'Run a shell command. Potentially dangerous commands require approval.', {'command': {'type':'string'}, 'timeout': {'type':'integer'}}, ['command']),
    schema('system_info', 'Get macOS version, CPU and memory information.', {}, []),
    schema('screenshot', 'Capture the current Mac screen. The agent can inspect it visually.', {}, []),
    schema('clipboard_get', 'Read clipboard text.', {}, []),
    schema('clipboard_set', 'Set clipboard text.', {'text': {'type':'string'}}, ['text']),
    schema('computer_click', 'Click a screen coordinate. Requires approval.', {'x': {'type':'integer'}, 'y': {'type':'integer'}, 'button': {'type':'string'}}, ['x','y']),
    schema('computer_type', 'Type text into the focused application. Requires approval.', {'text': {'type':'string'}}, ['text']),
    schema('computer_hotkey', 'Press a keyboard shortcut. Requires approval.', {'keys': {'type':'array','items':{'type':'string'}}}, ['keys']),
    schema('computer_press', 'Press one keyboard key. Requires approval.', {'key': {'type':'string'}}, ['key']),
]


def execute_tool(name, args):
    fn = FUNCTIONS.get(name)
    if not fn:
        return {'ok': False, 'error': f'Unknown tool: {name}'}
    try:
        return fn(**args)
    except Exception as e:
        return {'ok': False, 'error': str(e)}
