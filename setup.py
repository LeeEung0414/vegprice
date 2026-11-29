# -*- coding: utf-8 -*-
"""채소 가격 한눈에 - 처음 한 번만 실행하는 설치 도우미 (setup.bat이 실행합니다)

하는 일
 1. GitHub 저장소 연결
 2. 5년치 시세 첫 수집 + 홈페이지 생성 (몇 분 걸림)
 3. GitHub에 첫 업로드 (브라우저 로그인 창이 한 번 뜸)
 4. 윈도우 작업 스케줄러에 '매시간 자동 실행' 등록
"""
import os, sys, shutil, subprocess, webbrowser

BASE = os.path.dirname(os.path.abspath(__file__))


def run(*cmd, check=True):
    r = subprocess.run(cmd, cwd=BASE, text=True, encoding='utf-8', errors='replace')
    if check and r.returncode != 0:
        print(f'\n[실패] {" ".join(cmd)}'); input('엔터를 누르면 종료합니다.'); sys.exit(1)
    return r


def out(*cmd):
    return subprocess.run(cmd, cwd=BASE, capture_output=True, text=True, encoding='utf-8', errors='replace').stdout.strip()


def main():
    print('=' * 56); print(' 채소 가격 한눈에 - 설치'); print('=' * 56)
    if not shutil.which('git'):
        print('\nGit이 없습니다. https://git-scm.com/download/win 에서 설치한 뒤 setup.bat을 다시 실행하세요.')
        webbrowser.open('https://git-scm.com/download/win'); input('엔터를 누르면 종료합니다.'); return

    print('\n먼저 GitHub에서 빈 저장소를 만들어 두세요 (https://github.com/new).')
    print('  - Repository name: vegprice (다른 이름도 가능)')
    print('  - Public 선택, README 추가는 체크하지 않음 → Create repository\n')
    user = input('GitHub 아이디: ').strip()
    repo = input('저장소 이름 [vegprice]: ').strip() or 'vegprice'
    if not user:
        print('아이디가 필요합니다.'); input(); return

    with open(os.path.join(BASE, '.gitignore'), 'w', encoding='utf-8') as f:
        f.write('logs/\n__pycache__/\n*.tmp\n')
    if not os.path.isdir(os.path.join(BASE, '.git')):
        run('git', 'init')
        run('git', 'checkout', '-B', 'main')
    if not out('git', 'config', 'user.name'):
        run('git', 'config', 'user.name', user)
    if not out('git', 'config', 'user.email'):
        run('git', 'config', 'user.email', f'{user}@users.noreply.github.com')
    url = f'https://github.com/{user}/{repo}.git'
    if out('git', 'remote'):
        run('git', 'remote', 'set-url', 'origin', url)
    else:
        run('git', 'remote', 'add', 'origin', url)

    print('\n[1/3] 5년치 시세를 처음 모읍니다. 몇 분 걸려요...')
    run(sys.executable, 'vegprice.py', '--force', '--no-push')

    print('\n[2/3] GitHub에 올립니다. 로그인 창이 뜨면 로그인해 주세요.')
    run('git', 'add', '-A')
    run('git', 'commit', '-m', '처음 설치', check=False)
    run('git', 'push', '-u', 'origin', 'main')

    print('\n[3/3] 매시간 자동 실행을 등록합니다 (작업 이름: VegPrice).')
    bat = os.path.join(BASE, 'run.bat')
    run('schtasks', '/Create', '/F', '/TN', 'VegPrice', '/TR', f'"{bat}"', '/SC', 'HOURLY', '/MO', '1', '/ST', '07:47')

    page = f'https://{user}.github.io/{repo}/'
    print('\n' + '=' * 56)
    print(' 거의 끝났어요! 마지막으로 GitHub Pages를 켜 주세요.')
    print(f'  1) 열리는 페이지(https://github.com/{user}/{repo}/settings/pages)에서')
    print('  2) Source: Deploy from a branch')
    print('  3) Branch: main, 폴더: /docs  → Save')
    print(f'\n 1~2분 뒤 홈페이지 주소: {page}')
    print(' 휴대폰에서 이 주소를 열고 "홈 화면에 추가" 해 두면 편해요.')
    print('=' * 56)
    webbrowser.open(f'https://github.com/{user}/{repo}/settings/pages')
    with open(os.path.join(BASE, '홈페이지주소.txt'), 'w', encoding='utf-8') as f:
        f.write(page + '\n')
    input('\n엔터를 누르면 종료합니다.')


if __name__ == '__main__':
    main()
