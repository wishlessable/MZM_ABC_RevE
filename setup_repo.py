# -*- coding: utf-8 -*-
"""从 git 仓库恢复时运行一次。可以重复运行，不会覆盖已有改动。

  C:\\Python39\\python.exe -X utf8 -B setup_repo.py [Windows 用户名]

1. 在本机 .git/config 写入换名规则：图纸和脚本里的路径含 Windows 用户名，git 入库时换成占位符，
   检出时换回。规则不进仓库，所以每个新克隆都要设置；设置之前不要提交。
2. 把工作区文件里的占位符换成用户名。
3. 补齐脚本需要、而 git 不保存的空目录。

图纸里的器件库是绝对路径，仓库应放在 C:\\Users\\<用户名>\\Desktop\\Projects\\MZM_ABC_RevE_Claude；
放在别处时按 README 第 2 节替换路径。
"""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
TOKEN = '__WIN' + 'USER__'      # 分开写，免得检出时把本文件也换掉
EMPTY = '''
sim/MZM_LP_Comp/Qucs
sim/MZM_Temp/Qucs
sim/MZM_Temp/cache/independent
sim/MZM_Temp/cache/mlight
sim/MZM_UVLO/CandidateD/reruns
sim/MZM_UVLO/CandidateD/runs
sim/MZM_UVLO/Qucs
sim/MZM_UVLO/diagnostics/span
sim/MZM_UVLO/preview
sim/MZM_UVLO/records
sim/MZM_UVLO/sims
sim/MZM_UVLO/traces
workspace/MZM_ABC_Boot_prj
workspace/MZM_ABC_UVLO_prj
'''.split()


def git(*args):
    return subprocess.run(['git', '-C', str(ROOT), *args], check=True, stdout=subprocess.PIPE).stdout


def user_name():
    if len(sys.argv) > 1:
        return sys.argv[1]
    parts = ROOT.parts
    return parts[parts.index('Users') + 1] if 'Users' in parts[:-2] else Path.home().name


def main():
    name = user_name()
    if not re.fullmatch(r'[\w .-]+', name) or TOKEN in name:
        raise ValueError(f'用户名 {name!r} 含有不支持的字符，请在命令后面写明用户名。')
    for key, old, new in (('clean', name.replace('.', r'\.'), TOKEN), ('smudge', TOKEN, name)):
        git('config', 'filter.localname.' + key, f"LC_ALL=C sed -b 's/{old}/{new}/g'")
    git('config', 'filter.localname.required', 'true')      # 换名失败就停止提交，不把原名存进去
    git('config', 'core.quotepath', 'false')
    changed = []
    for rel in git('ls-files', '-z').decode('utf-8').split('\0'):
        f = ROOT / rel
        if rel and f.is_file():
            b = f.read_bytes()
            if TOKEN.encode() in b:
                f.write_bytes(b.replace(TOKEN.encode(), name.encode('utf-8')))
                changed.append(rel)
    if changed:
        git('add', '--', *changed)      # 只刷新索引里的文件长度；换回占位符后内容与仓库相同，不会产生改动
    for rel in EMPTY:
        (ROOT / rel).mkdir(parents=True, exist_ok=True)
    print(f'用户名 {name}：换名规则已写入 .git/config，替换了 {len(changed)} 个文件，空目录 {len(EMPTY)} 个已就绪。')


if __name__ == '__main__':
    main()
