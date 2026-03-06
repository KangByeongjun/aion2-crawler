@echo off
echo === Aion2 크롤러 Windows 빌드 ===
echo.

pip install pyinstaller flask requests
pyinstaller aion2_crawler.spec --clean

echo.
echo 빌드 완료! dist\Aion2크롤러.exe 파일을 배포하세요.
pause
