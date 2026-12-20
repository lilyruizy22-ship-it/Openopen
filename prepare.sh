set -eu
mkdir -p static
cp index.html style.css icon.svg manifest.webmanifest static/
sed -i 's|<script>.*</script><script src="app.js">|<script src="app.js">|' static/index.html
cp mobile.js static/app.js
cat mobile.css >> static/style.css
pip install -r requirements.txt
