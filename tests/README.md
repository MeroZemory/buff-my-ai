# Maintainer checks / 유지보수 확인

Run the suite from the repository root with Python 3.11.
All fixtures are local.
Installer tests use isolated projects and private state folders.
The browser tests use disposable copies and inspect downloaded files.

저장소 최상위 폴더에서 Python 3.11로 시험하세요.
설치 시험은 분리된 프로젝트와 비공개 기록 폴더를 씁니다.
브라우저 시험은 연습용 사본을 열고 실제로 저장된 파일을 대조합니다.

- `python -I -B install/manage.py validate`
- `python -B -m unittest discover -s tests -v`

The suite checks [project setup](../SETUP.md), [batch integrity](../bundle/checks/FORMAT.md), [example behavior](../examples/README.md) and [evaluation planning](../evals/README.md).
It does not measure the quality of model answers.
For release packaging, follow the [manifest instructions](../install/targets/records.md).

자동 시험으로는 AI 답변의 품질을 평가할 수 없습니다.
실제 사용 효과는 [별도 비교](../evals/README.ko.md)로 확인하세요.

## English

The basic checks use Python 3.11.
You can try the chat and order example without Python.
From the repository root, run these commands.
Replace `a.csv` with the absolute path to your downloaded file; put the path in quotes if it contains spaces.

```sh
cd tests
python -m unittest -v
python check_orders.py a.csv
```

The checker reads the saved file and compares it with independently fixed records.
Exit code `0` means a match, `1` means a mismatch, and `2` means the file could not be verified, including unreadable files, invalid CSV syntax or incorrect columns.
`orders.csv` has columns `key,number,amount`.
Rows can appear in either order.
Duplicate, missing or unexpected keys and changes to IDs or amounts fail the check.

The page is `examples/orders/index.html`.
`#download` is the download button, `#language` switches locale, and rows use `data-key="r1"` and `data-key="r2"`.
The starting page deliberately fails the checker.
After correcting your practice copy, refresh its open browser tab, download a fresh file with the same button, and open the saved file as text to inspect its contents.
Viewing the output of a function alone does not verify browser download.

## 한국어

기본 시험에는 Python 3.11을 씁니다.
대화와 주문 예제는 Python 없이도 써 볼 수 있습니다.
저장소 최상위 폴더에서 다음 명령을 실행하세요.
`a.csv`는 내려받은 파일의 절대 경로로 바꾸세요.
경로에 공백이 있으면 따옴표로 감싸세요.

```sh
cd tests
python -m unittest -v
python check_orders.py a.csv
```

판정기는 저장된 파일을 읽어 별도로 고정한 정답과 비교합니다.
종료 코드 `0`은 일치, `1`은 불일치, `2`는 확인 불가를 뜻합니다.
파일을 읽을 수 없거나 CSV 문법 또는 열 형식에 오류가 있으면 확인 불가입니다.
`orders.csv`의 열은 `key,number,amount`입니다.
행 순서는 상관없으며 키의 중복·누락·예상 외 추가와 값의 변경은 불일치입니다.

화면 파일은 `examples/orders/index.html`입니다.
`#download`는 내려받기 버튼, `#language`는 언어 전환 버튼이며, 행에는 `data-key="r1"`과 `data-key="r2"`가 있습니다.
처음 제공된 화면에서 받은 파일은 의도적으로 판정에 실패합니다.
실습 사본을 수정한 뒤 열려 있는 브라우저 탭을 새로고침하세요.
같은 버튼으로 파일을 다시 내려받고 저장된 파일을 텍스트로 열어 내용을 직접 확인하세요.
함수 출력만 확인한 것은 브라우저 내려받기까지 확인한 것이 아닙니다.

## Optional browser checks / 선택 브라우저 확인

The standard suite skips browser checks when Playwright or Google Chrome is unavailable.
To enable them, install Playwright in the maintainer environment (`python -m pip install playwright`) and install Google Chrome.
Set `CHROME_PATH` to the Chrome executable if it is not found automatically.
The suite opens a disposable copy, clicks the real download button before and after a correction, and checks the actual downloaded files.
It also checks both versions of the scroll fixture.

Playwright 또는 Google Chrome이 없으면 기본 시험에서 브라우저 확인을 건너뜁니다.
확인하려면 유지보수 환경에 Playwright를 설치하고 (`python -m pip install playwright`) Google Chrome을 설치하세요.
Chrome이 자동으로 검색되지 않으면 `CHROME_PATH`에 실행 파일 경로를 지정하세요.
시험은 일회용 사본에서 수정 전후 실제 내려받기 버튼과 저장된 파일을 확인합니다.
스크롤 실습의 두 상태도 확인합니다.
