import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from bs4 import BeautifulSoup

# 1. Setup the Selenium WebDriver
options = webdriver.ChromeOptions()
driver = webdriver.Chrome(options=options)

grand_final_data = []
voting_matrix_data = []
song_metadata = []

print("Starting Eurovision Web Scraper...")

# Load the INITIAL page only once
current_year = 2016
driver.get(f"https://eurovisionworld.com/eurovision/{current_year}")

# Click the consent button if it appears on the first load
try:
    cookie_button = WebDriverWait(driver, 3).until(
        EC.element_to_be_clickable((By.XPATH, "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'consent')]"))
    )
    cookie_button.click()
    print(" -> Clicked consent button.")
except TimeoutException:
    pass

# Loop to extract and click through the years
while current_year <= 2023:
    print(f"Extracting data for {current_year}...")
    
    try:
        # Explicitly wait for the main table to load
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, "v_table_main"))
        )
        
        # Pass the loaded HTML to BeautifulSoup
        soup = BeautifulSoup(driver.page_source, "html.parser")
        
        # --- RESOURCE 1: Grand Final Results ---
        main_table = soup.find("table", class_="v_table_main")
        if main_table:
            rows = main_table.find("tbody").find_all("tr")
            for row in rows:
                cols = row.find_all("td")
                if len(cols) >= 7:
                    rank = cols[0].text.strip()
                    country = cols[1].text.strip()
                    
                    artist_song_html = cols[2]
                    for br in artist_song_html.find_all("br"):
                        br.replace_with("|")
                    
                    artist_song_text = artist_song_html.get_text().strip()
                    parts = [p.strip() for p in artist_song_text.split("|") if p.strip()]
                    
                    if len(parts) > 1:
                        song = " ".join(parts[:-1])
                        artist = parts[-1]
                    else:
                        song = parts[0]
                        artist = "Unknown"
                        
                    points_total = cols[3].text.strip()
                    
                    tele_div = cols[4].find("div", class_="vtsoteju_1")
                    jury_div = cols[4].find("div", class_="vtsoteju_2")
                    televote = tele_div.text.strip() if tele_div else ""
                    jury = jury_div.text.strip() if jury_div else ""
                    
                    running_order = cols[6].text.strip()
                    
                    grand_final_data.append({
                        "Year": current_year,
                        "Rank": rank,
                        "Country": country,
                        "Artist": artist,
                        "Song": song,
                        "Total_Points": points_total,
                        "Televote_Points": televote,
                        "Jury_Points": jury,
                        "Running_Order": running_order
                    })

        # --- RESOURCE 2: Voting Matrix ---
        matrix_table = soup.find("table", class_="scoreboard_table")
        if matrix_table:
            point_cells = matrix_table.find_all("td", attrs={"data-to": True, "data-from": True})
            for cell in point_cells:
                points = cell.text.strip()
                if points.isdigit():
                    voting_matrix_data.append({
                        "Year": current_year,
                        "Receiving_Country": cell["data-to"],
                        "Giving_Country": cell["data-from"],
                        "Points": points
                    })

        # --- RESOURCE 3: Song Metadata ---
        info_div = soup.find("div", class_="voting_info")
        location_text = "Unknown"
        if info_div:
            for p in info_div.find_all("p"):
                if "Location:" in p.text:
                    location_text = p.text.split("Location:")[1].split("\n")[0].strip()
                    break
                elif "Host city:" in p.text:
                    location_text = p.text.split("Host city:")[1].split("\n")[0].strip()
                    break
        
        song_metadata.append({
            "Year": current_year,
            "Host_Location": location_text
        })
        
        # ==========================================================
        # NAVIGATION: Click the link to go to the next year
        # ==========================================================
        next_year = current_year + 1
        if next_year <= 2023:
            print(f" -> Navigating to {next_year} via link click...")
            
            next_link = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, f"//a[contains(@href, '/eurovision/{next_year}')]"))
            )
            
            # Instead of next_link.click(), use JavaScript to bypass the interception
            driver.execute_script("arguments[0].click();", next_link)
            
        current_year = next_year
            
        current_year = next_year
                    
    except TimeoutException:
        print(f"Timeout waiting for elements on year {current_year}.")
        # If a page fails to load, force it to the next year so the script doesn't crash
        current_year += 1
        if current_year <= 2023:
            driver.get(f"https://eurovisionworld.com/eurovision/{current_year}")
            
    time.sleep(2)

driver.quit()

print("Exporting data to CSV...")
pd.DataFrame(grand_final_data).to_csv("grand_final_results.csv", index=False, encoding='utf-8')
pd.DataFrame(voting_matrix_data).to_csv("voting_matrix.csv", index=False, encoding='utf-8')
pd.DataFrame(song_metadata).to_csv("song_metadata.csv", index=False, encoding='utf-8')
print("Done! Files saved.")