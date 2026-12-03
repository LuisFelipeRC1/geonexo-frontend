"""Optional Edge smoke for the real local WAID/U-Net v2 cylindrical preview."""
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options
from selenium.webdriver.edge.service import Service
from selenium.webdriver.support.ui import WebDriverWait


ROOT = Path(__file__).resolve().parents[1]
options = Options()
options.binary_location = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
options.add_argument('--headless=new')
options.add_argument('--window-size=1440,1100')
options.set_capability('ms:loggingPrefs', {'browser': 'ALL'})
driver = webdriver.Edge(service=Service(str(ROOT / '.cache/msedgedriver.exe')), options=options)
try:
    driver.get('http://127.0.0.1:8505')
    wait = WebDriverWait(driver, 90)
    wait.until(lambda d: d.find_elements(By.TAG_NAME, 'iframe'))
    driver.switch_to.frame(driver.find_element(By.TAG_NAME, 'iframe'))
    wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, "button[aria-label='Tipo de análise']"))
    wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, "button[aria-label='Visão 3D']"))
    assert len(driver.find_elements(By.CSS_SELECTOR, "nav[aria-label='Telas principais'] button")) == 3
    assert driver.find_element(By.CSS_SELECTOR, "button[aria-label='Visão 2D']").get_attribute('aria-pressed') == 'true'
    driver.find_element(By.CSS_SELECTOR, "button[aria-label='Visão 3D']").click()
    driver.switch_to.default_content()
    wait.until(lambda d: not d.find_elements(By.CSS_SELECTOR, '[data-testid="stDialog"]'))
    driver.switch_to.frame(driver.find_element(By.TAG_NAME, 'iframe'))
    panel = wait.until(lambda d: d.find_element(By.CSS_SELECTOR, '.cylinder-panel'))
    assert 'geometria esquemática' in panel.text.lower()
    assert 'Raio normalizado = 1' in panel.text
    wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, '.cylinder-panel .js-plotly-plot'))
    assert not driver.find_elements(By.CSS_SELECTOR, '.science-grid')
    plot = panel.find_element(By.CSS_SELECTOR, '.js-plotly-plot')
    controls = driver.execute_script('return {orbit: arguments[0]._fullLayout?.scene?.dragmode, wheel: arguments[0]._context?.scrollZoom}', plot)
    assert controls == {'orbit': 'orbit', 'wheel': True}, controls
    assert driver.find_element(By.CSS_SELECTOR, "button[aria-label='Visão 3D']").get_attribute('aria-pressed') == 'true'
    assert driver.find_element(By.CSS_SELECTOR, "button[aria-label='Girar 30 graus à esquerda']").is_enabled()
    print('cylinder: inline real 3D figure, keyboard controls and schematic labels')
    driver.find_element(By.XPATH, "//label[contains(., 'Regiões reconstruídas')]/input").click()
    wait.until(lambda d: 'Azul: estimativas aceitas' in d.find_element(By.CSS_SELECTOR, '.cylinder-reading').text)
    driver.find_element(By.XPATH, "//label[contains(., 'Incerteza do modelo')]/input").click()
    wait.until(lambda d: 'risk_db' in d.find_element(By.CSS_SELECTOR, '.cylinder-reading').text)
    assert driver.find_elements(By.CSS_SELECTOR, '.cylinder-panel .js-plotly-plot')
    print('cylinder: reconstruction and risk layers accessible in the same screen')
    driver.save_screenshot(str(ROOT / 'docs/screenshots/frontend-premium/cylinder-preview.png'))
    driver.find_element(By.XPATH, "//button[contains(., 'Voltar à visão 2D')]").click()
    wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, '.science-grid'))
    assert not driver.find_elements(By.CSS_SELECTOR, '.cylinder-panel')
    assert len(driver.find_elements(By.CSS_SELECTOR, "nav[aria-label='Telas principais'] button")) == 3
    print('cylinder: returned to 2D without a fourth screen or dialog')
    errors = [entry for entry in driver.get_log('browser') if entry['level'] == 'SEVERE']
    assert not errors, errors
    print('cylinder: no severe browser errors')
finally:
    driver.quit()
