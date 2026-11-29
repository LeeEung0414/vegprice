채소 가격 한눈에 - 설치 방법 (윈도우 서버 컴퓨터)
====================================================

이 프로그램이 하는 일
- 매시간(매일 24번) KAMIS에 새 시세가 올라왔는지 확인합니다.
- 새 시세가 있을 때만 홈페이지를 새로 만들어 GitHub Pages에 올립니다.
- 홈페이지 주소는 https://<GitHub아이디>.github.io/vegprice/ 이고, 휴대폰 어디서든 열립니다.
- 자료: KAMIS 중도매인 판매가(17개 품목), 가락시장 경락가(로메인·셀러리·브로콜리),
  온라인 가격조사(온라인몰 평균·최저가). 5년 비교와 3개월 계절 전망을 함께 보여줍니다.


준비물 (한 번만)
----------------
1) 파이썬 설치: https://www.python.org/downloads/
   설치 첫 화면에서 "Add python.exe to PATH"를 꼭 체크하세요.
2) Git 설치: https://git-scm.com/download/win  (모두 기본값으로 '다음')
3) GitHub 가입: https://github.com  (무료)
4) GitHub에서 빈 저장소 만들기: https://github.com/new
   - Repository name: vegprice
   - Public 선택
   - "Add a README file"은 체크하지 않음 → Create repository


설치 (한 번만, 약 5분)
----------------------
1) 이 폴더를 C:\vegprice 처럼 한글·띄어쓰기 없는 곳에 압축 풀기
2) setup.bat 더블클릭
3) GitHub 아이디와 저장소 이름(vegprice)을 입력
4) 5년치 시세를 처음 모읍니다(몇 분). 그다음 GitHub 로그인 창이 뜨면 로그인
5) 마지막에 열리는 GitHub 페이지(Settings → Pages)에서
   Source: Deploy from a branch / Branch: main, 폴더: /docs → Save
6) 1~2분 뒤 홈페이지 주소(폴더의 '홈페이지주소.txt')를 휴대폰에서 열고
   "홈 화면에 추가" 해 두면 앱처럼 쓸 수 있어요.

설치가 끝나면 윈도우 작업 스케줄러에 'VegPrice' 작업이 등록되어 매시간 47분에 실행됩니다.
서버 컴퓨터가 켜져 있고 로그인된 상태면 계속 돌아갑니다.


평소 쓰는 법
------------
- 할 일 없음. 새 시세가 나오면 홈페이지가 알아서 바뀝니다.
- 지금 바로 갱신: update_now.bat 더블클릭
- 실행 기록: logs\run.log  ("새 시세 없음"이면 정상)


바꾸고 싶을 때
--------------
- 다음 달 수급·기상 방향(▲상방/▼하방/중립)과 근거: notes.json 을 메모장으로 열어 고치고 저장
  (KREI 농업관측, 농식품부, 기상청 발표가 나오면 갱신). 저장 후 update_now.bat 실행.
- 맨 위 관심 품목: vegprice.py 의 PIN = ['쪽파', '로메인', '셀러리', '브로콜리'] 줄을 고침
- 품목 추가·삭제: vegprice.py 위쪽의 WHOLESALE / GARAK / ONLINE 목록


문제가 생기면
-------------
- logs\run.log 의 마지막 줄을 확인하세요.
  "게시 실패" → 인터넷 또는 GitHub 로그인 문제. update_now.bat 을 실행해 로그인 창이 뜨면 다시 로그인.
  "오류 ... HTTP" → KAMIS 사이트 점검 중일 수 있어요. 다음 시간에 자동으로 다시 시도합니다.
- 자동 실행 중지: 작업 스케줄러에서 'VegPrice' 작업 사용 안 함 (또는 명령 프롬프트에서
  schtasks /Delete /TN VegPrice /F)


참고
----
- 전망은 과거 5년 계절 패턴 통계값이라 참고용입니다. 정부 수매·출하정지, 기상 이변은 숫자에 반영되지 않아요.
- GitHub Pages(무료)는 저장소가 Public이어야 하고, 홈페이지는 주소를 아는 누구나 볼 수 있어요
  (공개 시세 자료만 담겨 있음).
- KAMIS 사이트 구조가 바뀌면 수집이 멈출 수 있어요. 그때는 run.log 내용을 Claude에게 보여 주세요.
