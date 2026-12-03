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
    wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, "button[aria-label='Prévia cilíndrica 3D']"))
    assert len(driver.find_elements(By.CSS_SELECTOR, "nav[aria-label='Telas principais'] button")) == 3
    assert driver.find_element(By.CSS_SELECTOR, "button[aria-label='Visão 2D selecionada']").get_attribute('aria-pressed') == 'true'
    driver.find_element(By.CSS_SELECTOR, "button[aria-label='Prévia cilíndrica 3D']").click()
    driver.switch_to.default_content()
    dialog = wait.until(lambda d: d.find_element(By.CSS_SELECTOR, '[data-testid="stDialog"]'))
    assert 'geometria esquemática' in dialog.text
    assert 'Raio normalizado = 1' in dialog.text
    wait.until(lambda d: dialog.find_elements(By.CSS_SELECTOR, '.js-plotly-plot'))
    plot = dialog.find_element(By.CSS_SELECTOR, '.js-plotly-plot')
    controls = driver.execute_script('return {orbit: arguments[0]._fullLayout?.scene?.dragmode, wheel: arguments[0]._context?.scrollZoom}', plot)
    assert controls == {'orbit': 'orbit', 'wheel': True}, controls
    print('cylinder: real 3D Plotly figure and schematic geometry labels')
    driver.find_element(By.XPATH, "//*[contains(text(), 'Regiões reconstruídas')]").click()
    dialog = wait.until(lambda d: d.find_element(By.CSS_SELECTOR, '[data-testid="stDialog"]'))
    wait.until(lambda d: 'estimativas aceitas' in dialog.text)
    driver.find_element(By.XPATH, "//*[contains(text(), 'Incerteza do modelo')]").click()
    dialog = wait.until(lambda d: d.find_element(By.CSS_SELECTOR, '[data-testid="stDialog"]'))
    wait.until(lambda d: 'risk_db' in dialog.text)
    assert dialog.find_elements(By.CSS_SELECTOR, '.js-plotly-plot')
    print('cylinder: reconstruction and risk layers accessible')
    driver.save_screenshot(str(ROOT / 'docs/screenshots/frontend-premium/cylinder-preview.png'))
    dialog.find_element(By.XPATH, ".//button[contains(., 'Voltar à visão 2D')]").click()
    wait.until(lambda d: not d.find_elements(By.CSS_SELECTOR, '[data-testid="stDialog"]'))
    driver.switch_to.frame(driver.find_element(By.TAG_NAME, 'iframe'))
    assert len(driver.find_elements(By.CSS_SELECTOR, "nav[aria-label='Telas principais'] button")) == 3
    print('cylinder: closed without adding a fourth screen')
    errors = [entry for entry in driver.get_log('browser') if entry['level'] == 'SEVERE']
    assert not errors, errors
    print('cylinder: no severe browser errors')
finally:
    driver.quit()
