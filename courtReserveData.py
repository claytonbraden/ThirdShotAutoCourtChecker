from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import time
import input_keys


options = Options()
options.headless = False
driver = webdriver.Chrome(options=options)

driver.get("https://mobileapp.courtreserve.com/Account/Login")
wait = WebDriverWait(driver, 15)

# --- Login ---
email_input = wait.until(EC.presence_of_element_located((By.NAME, "email")))
password_input = driver.find_element(By.NAME, "password")
email_input.send_keys(input_keys.email)
password_input.send_keys(input_keys.password)
login_button = wait.until(
    EC.element_to_be_clickable((By.CSS_SELECTOR, "button[data-testid='Continue']"))
)
login_button.click()
time.sleep(5)

# --- Go to reservations page ---
driver.get("https://mobileapp.courtreserve.com/Online/Reservations/Index/10702")
wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div[data-testid='reservation']")))

# --- Get the scrollable table ---
table = driver.find_element(By.CSS_SELECTOR, "table.k-scheduler-layout")
scroll_width = driver.execute_script("return arguments[0].scrollWidth", table)
viewport_width = driver.execute_script("return arguments[0].offsetWidth", table)

# --- Scroll through all columns to render all reservations ---
reservations = []
scroll_pos = 0
visited_keys = set()

while scroll_pos <= scroll_width:
    driver.execute_script(f"arguments[0].scrollLeft = {scroll_pos}", table)
    time.sleep(0.3)  # allow rendering
    
    reservation_divs = driver.find_elements(By.CSS_SELECTOR, "div[data-testid='reservation']")
    
    for div in reservation_divs:
        try:
            html = div.get_attribute("outerHTML")
            soup = BeautifulSoup(html, "html.parser")

            action_div = soup.select_one("div[data-testid='reservation-action']")
            time_div = soup.select_one("div[data-testid='reservation-times']")
            type_div = soup.select_one("span[data-testid='reservation-type']")

            if not action_div or not time_div:
                continue

            court = action_div.get("data-courtlabel")
            times = time_div.get_text(strip=True)
            res_type = type_div.get_text(strip=True) if type_div else "Unknown Type"

            extra_texts = [
                t.get_text(strip=True)
                for t in soup.select("div.reservation-container span, div.reservation-container div")
                if t.get_text(strip=True) not in (times, res_type)
            ]
            availability = " | ".join(extra_texts) if extra_texts else "No availability info"

            key = (court, times)
            if key not in visited_keys:
                reservations.append({
                    "court": court,
                    "times": times,
                    "type": res_type,
                    "availability": availability
                })
                visited_keys.add(key)

        except Exception as e:
            print(f"⚠️ Skipped a reservation: {e}")

    scroll_pos += viewport_width  # scroll by visible width each time

# --- Print all courts and reservations ---
for i in range(1, 14):
    court_name = f"Court #{i}"
    found = False
    for r in reservations:
        if r["court"] == court_name:
            print(f"{court_name} → {r['times']} | {r['type']} | {r['availability']}")
            found = True
    if not found:
        print(f"{court_name} → Available (no reservation)")

input("Press Enter to close browser...")
driver.quit()
