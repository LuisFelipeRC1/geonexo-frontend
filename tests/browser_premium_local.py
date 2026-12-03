"""Optional local browser smoke test (requires Selenium and matching Edge WebDriver)."""
from pathlib import Path
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options
from selenium.webdriver.edge.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException, WebDriverException

ROOT = Path(__file__).resolve().parents[1]
options = Options()
options.binary_location = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
options.add_argument("--headless=new")
options.add_argument("--window-size=1440,900")
options.set_capability("ms:loggingPrefs", {"browser": "ALL"})
driver = webdriver.Edge(service=Service(str(ROOT / ".cache/msedgedriver.exe")), options=options)
try:
    driver.get("http://127.0.0.1:8505")
    wait = WebDriverWait(driver, 120)
    wait.until(lambda d: d.find_elements(By.TAG_NAME, "iframe"))
    hidden = driver.find_element(By.CSS_SELECTOR, ".st-key-premium-hidden-toolbar")
    assert driver.execute_script("return getComputedStyle(arguments[0]).display", hidden) == "none"
    driver.switch_to.frame(driver.find_element(By.TAG_NAME, "iframe"))
    wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, ".app-shell"))
    wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".acoustic-image img")) >= 4)
    assert driver.find_element(By.CSS_SELECTOR, "button[aria-label='Tipo de análise']").text == "Lacuna simulada"
    assert "Reconstrução de imagens acústicas" in driver.find_element(By.CSS_SELECTOR, ".app-shell").text
    assert "MAE" in driver.find_element(By.CSS_SELECTOR, ".science-grid").text
    assert driver.find_element(By.CSS_SELECTOR, ".acoustic-image img").get_attribute("naturalWidth") != "0"
    driver.save_screenshot(str(ROOT / "docs/screenshots/frontend-premium/integrated-simulated.png"))
    print("default: 240-line simulated reconstruction, four images and reference metrics")
    driver.find_element(By.CSS_SELECTOR, "button[aria-label='Ampliar imagem · Original verdadeiro']").click()
    assert driver.find_element(By.CSS_SELECTOR, ".image-dialog-image").get_attribute("naturalWidth") != "0"
    driver.find_element(By.CSS_SELECTOR, "button[aria-label='Fechar imagem ampliada']").click()
    assert not driver.find_elements(By.CSS_SELECTOR, ".image-dialog-image")
    print("image zoom: opens and closes")
    driver.find_element(By.XPATH, "//nav[@aria-label='Telas principais']//button[contains(., 'Produtividade')]").click()
    assert driver.find_elements(By.CSS_SELECTOR, ".acoustic-image img")
    assert "IA de texto: Groq" in driver.find_element(By.CSS_SELECTOR, ".copilot-panel").text
    driver.save_screenshot(str(ROOT / "docs/screenshots/frontend-premium/integrated-productivity.png"))
    print("productivity: real image and Copilot model identity")
    driver.find_element(By.XPATH, "//nav[@aria-label='Telas principais']//button[contains(., 'Incerteza')]").click()
    assert len(driver.find_elements(By.CSS_SELECTOR, ".acoustic-image img")) >= 3
    driver.save_screenshot(str(ROOT / "docs/screenshots/frontend-premium/integrated-uncertainty.png"))
    print("uncertainty: model, reviewed and risk images")
    driver.find_element(By.XPATH, "//nav[@aria-label='Telas principais']//button[contains(., 'Reconstrução')]").click()
    driver.find_element(By.CSS_SELECTOR, "button[aria-label='Tipo de análise']").click()
    driver.find_element(By.XPATH, "//*[@role='option' and contains(., 'Imagem completa')]").click()
    time.sleep(2)
    driver.switch_to.default_content()
    def active_frame(expected):
        try:
            driver.switch_to.default_content()
            driver.switch_to.frame(driver.find_element(By.TAG_NAME, "iframe"))
            return expected in driver.find_element(By.CSS_SELECTOR, ".app-shell").text
        except (NoSuchElementException, StaleElementReferenceException, WebDriverException):
            return False
    wait.until(lambda _: active_frame("tatu22") and "Imagem completa" in driver.find_element(By.CSS_SELECTOR, ".app-shell").text and len(driver.find_elements(By.CSS_SELECTOR, ".acoustic-image img")) == 1)
    assert len(driver.find_elements(By.CSS_SELECTOR, ".acoustic-image img")) == 1
    assert "nenhuma reconstrução" in driver.find_element(By.CSS_SELECTOR, ".app-shell").text.casefold()
    print("complete: only measured image; no invented reconstruction")
    driver.find_element(By.CSS_SELECTOR, "button[aria-label='Selecionar poço']").click()
    driver.find_element(By.XPATH, "//*[@role='option' and contains(., 'antilope37')]").click()
    wait.until(lambda _: active_frame("antilope37") and "geonexo-unet-v2" in driver.find_element(By.CSS_SELECTOR, ".app-shell").text)
    driver.find_element(By.CSS_SELECTOR, "button[aria-label='Selecionar arquivo']").click()
    time.sleep(0.3)
    driver.find_element(By.XPATH, "//*[@role='option' and contains(., 'AMP09')]").click()
    time.sleep(2)
    wait.until(lambda _: active_frame("AMP09"))
    assert "AMP09" in driver.find_element(By.CSS_SELECTOR, ".app-shell").text
    try:
        # A fresh container downloads the public WAID recut on first access.
        WebDriverWait(driver, 90).until(lambda d: active_frame("AMP09") and len(d.find_elements(By.CSS_SELECTOR, ".acoustic-image img")) >= 4)
    except Exception:
        print("natural state:", repr(driver.find_element(By.CSS_SELECTOR, ".app-shell").text[:1200]))
        print("natural images available:", len(driver.find_elements(By.CSS_SELECTOR, ".acoustic-image img")))
        raise
    assert "11.160 medições" in driver.find_element(By.CSS_SELECTOR, ".app-shell").text
    assert "38" in driver.find_element(By.CSS_SELECTOR, ".app-shell").text
    print("natural images:", len(driver.find_elements(By.CSS_SELECTOR, ".acoustic-image img")))
    assert len(driver.find_elements(By.CSS_SELECTOR, ".acoustic-image img")) >= 4
    driver.save_screenshot(str(ROOT / "docs/screenshots/frontend-premium/integrated-natural.png"))
    assert "MAE\n" not in driver.find_element(By.CSS_SELECTOR, ".science-grid").text
    driver.find_element(By.XPATH, "//nav[@aria-label='Telas principais']//button[contains(., 'Produtividade')]").click()
    note = driver.find_element(By.CSS_SELECTOR, "textarea[aria-label='Observações do especialista']")
    note.send_keys("Conferir aquisição no intervalo AMP09.")
    driver.find_element(By.CSS_SELECTOR, ".detail-heading").click()
    time.sleep(2)
    active_frame("antilope37")
    assert "Conferir aquisição no intervalo AMP09." in driver.find_element(By.CSS_SELECTOR, "textarea[aria-label='Observações do especialista']").get_attribute("value")
    driver.find_element(By.XPATH, "//button[contains(., 'Manter em aberto')]").click()
    time.sleep(2)
    active_frame("antilope37")
    print("review state:", driver.find_element(By.CSS_SELECTOR, ".queue-item.selected .priority-badge").text)
    assert driver.find_element(By.CSS_SELECTOR, ".queue-item.selected .priority-badge").text == "Em aberto"
    driver.find_element(By.XPATH, "//header//button[contains(., 'Relatório')]").click()
    local_dialog = driver.find_element(By.CSS_SELECTOR, "[role='dialog']")
    assert "antilope37" in local_dialog.text.lower()
    local_dialog.find_element(By.XPATH, ".//button[contains(., 'Solicitar exportação')]").click()
    driver.switch_to.default_content()
    wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, "[role='dialog']"))
    dialog = driver.find_element(By.CSS_SELECTOR, "[role='dialog']")
    assert "antilope37" in dialog.text.lower()
    assert "AMP09" in dialog.text
    print("report: interval retained")
    dialog.find_element(By.XPATH, ".//button[contains(., 'Preparar PDF e matrizes')]").click()
    wait.until(lambda d: d.find_elements(By.XPATH, "//button[contains(., 'Baixar relatório')]") or d.find_elements(By.XPATH, "//a[contains(., 'Baixar relatório')]"))
    print("report: PDF prepared")
    driver.find_element(By.XPATH, "//button[contains(., 'Fechar relatório')]").click()
    time.sleep(1)
    active_frame("antilope37")
    driver.find_element(By.CSS_SELECTOR, "button[aria-label='Selecionar poço']").click()
    driver.find_element(By.XPATH, "//*[@role='option' and contains(., 'tatu22')]").click()
    wait.until(lambda _: active_frame("tatu22") and "geonexo-unet-v2" in driver.find_element(By.CSS_SELECTOR, ".app-shell").text)
    driver.find_element(By.XPATH, "//nav[@aria-label='Telas principais']//button[contains(., 'Reconstrução')]").click()
    WebDriverWait(driver, 15).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".acoustic-image img")) >= 4)
    science = driver.find_element(By.CSS_SELECTOR, ".science-grid").text
    assert "MAE" in science and "RMSE" in science
    print("simulated: images", len(driver.find_elements(By.CSS_SELECTOR, ".acoustic-image img")), "metrics available")
    driver.find_element(By.XPATH, "//nav[@aria-label='Telas principais']//button[contains(., 'Incerteza')]").click()
    assert driver.find_elements(By.CSS_SELECTOR, "button[aria-label='Política de revisão']")
    driver.find_element(By.CSS_SELECTOR, "button[aria-label='Política de revisão']").click()
    assert {"Maior cobertura", "Equilíbrio", "Mais revisão"} <= {e.text for e in driver.find_elements(By.CSS_SELECTOR, "[role='option']")}
    driver.find_element(By.XPATH, "//*[@role='option' and contains(., 'Mais revisão')]").click()
    time.sleep(2)
    active_frame("tatu22")
    driver.find_element(By.XPATH, "//nav[@aria-label='Telas principais']//button[contains(., 'Incerteza')]").click()
    assert driver.find_element(By.CSS_SELECTOR, "button[aria-label='Política de revisão']").text == "Mais revisão"
    print("uncertainty policy: Mais revisão")
    driver.find_element(By.XPATH, "//nav[@aria-label='Telas principais']//button[contains(., 'Produtividade')]").click()
    driver.find_element(By.CSS_SELECTOR, "textarea[aria-label='Mensagem para o Copilot']").send_keys("Resuma as medições e as regiões em aberto neste intervalo.")
    driver.find_element(By.CSS_SELECTOR, "button[aria-label='Enviar mensagem']").click()
    wait.until(lambda _: active_frame("tatu22") and driver.find_elements(By.CSS_SELECTOR, ".copilot-turn .chat-response"))
    copilot = driver.find_element(By.CSS_SELECTOR, ".copilot-panel").text
    assert not driver.find_elements(By.CSS_SELECTOR, ".response-origin")
    assert "posições em aberto" in copilot
    print("copilot response: paired with its question, no per-message attribution")
    driver.find_element(By.CSS_SELECTOR, "textarea[aria-label='Mensagem para o Copilot']").send_keys("Quais regiões devo revisar primeiro?")
    driver.find_element(By.CSS_SELECTOR, "button[aria-label='Enviar mensagem']").click()
    blank_since = None
    longest_blank = 0.0
    watch_until = time.monotonic() + 12
    while time.monotonic() < watch_until:
        visible = active_frame("tatu22") and bool(driver.find_elements(By.CSS_SELECTOR, ".app-shell"))
        now = time.monotonic()
        if visible:
            if blank_since is not None:
                longest_blank = max(longest_blank, now - blank_since)
                blank_since = None
        elif blank_since is None:
            blank_since = now
        if visible and len(driver.find_elements(By.CSS_SELECTOR, ".copilot-turn .chat-response")) == 2:
            break
        time.sleep(0.1)
    if blank_since is not None:
        longest_blank = max(longest_blank, time.monotonic() - blank_since)
    assert longest_blank < 1.0, f"workspace disappeared for {longest_blank:.2f}s"
    print(f"copilot request: longest workspace gap {longest_blank:.2f}s")
    wait.until(lambda _: active_frame("tatu22") and len(driver.find_elements(By.CSS_SELECTOR, ".copilot-turn")) == 2)
    assert driver.find_element(By.CSS_SELECTOR, ".app-shell").is_displayed()
    assert ("Preparando resposta" in driver.find_elements(By.CSS_SELECTOR, ".copilot-turn")[1].text
            or driver.find_elements(By.CSS_SELECTOR, ".copilot-turn")[1].find_elements(By.CSS_SELECTOR, ".chat-response"))
    wait.until(lambda _: active_frame("tatu22") and len(driver.find_elements(By.CSS_SELECTOR, ".copilot-turn .chat-response")) == 2)
    turns = driver.find_elements(By.CSS_SELECTOR, ".copilot-turn")
    assert "Resuma as medições" in turns[0].text and "Quais regiões" in turns[1].text
    print("copilot conversation: two paired turns; workspace remained visible while waiting")
    errors = [item for item in driver.get_log("browser") if item["level"] == "SEVERE"]
    assert not errors, errors
    print("browser console: no severe errors")
    driver.set_window_size(1180, 800)
    driver.switch_to.default_content()
    active_frame("tatu22")
    assert driver.execute_script("return document.documentElement.scrollWidth <= window.innerWidth + 2")
    print("notebook viewport: no horizontal overflow")
finally:
    driver.quit()
