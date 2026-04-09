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
# options.add_argument('--headless') # Uncomment to run in the background
driver = webdriver.Chrome(options=options)

grand_final_data = []
voting_matrix_data = []
song_metadata = []

# Scraping recent years (adjust the range as needed for your project)
years_to_scrape = range(2016, 2024) 

print("Starting Eurovision Web Scraper...")

for year in years_to_scrape:
    url = f"https://eurovisionworld.com/eurovision/{year}"
    print(f"Loading data for {year}...")
    driver.get(url)
    
    try:
        # Explicitly wait for the main table to load
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, "v_table_main"))
        )
        
        # Pass the loaded HTML to BeautifulSoup for much faster/safer parsing
        soup = BeautifulSoup(driver.page_source, "html.parser")
        
        # --- RESOURCE 1: Grand Final Results ---
        main_table = soup.find("table", class_="v_table_main")
        
        if main_table:
            rows = main_table.find("tbody").find_all("tr")
            for row in rows:
                cols = row.find_all("td")
                
                # Check that this is a valid data row with all 7 columns
                if len(cols) >= 7:
                    rank = cols[0].text.strip()
                    country = cols[1].text.strip()
                    
                    # 1. Fix the Song/Artist split by targeting the <br> tag
                    artist_song_html = cols[2]
                    # We temporarily replace the <br> tag with a pipe "|" so we can split it safely
                    for br in artist_song_html.find_all("br"):
                        br.replace_with("|")
                    
                    artist_song_text = artist_song_html.get_text().strip()
                    parts = [p.strip() for p in artist_song_text.split("|") if p.strip()]
                    
                    if len(parts) > 1:
                        song = " ".join(parts[:-1]) # Joins multi-word songs safely
                        artist = parts[-1]          # The last part is always the artist
                    else:
                        song = parts[0]
                        artist = "Unknown"
                        
                    points_total = cols[3].text.strip()
                    
                    # 2. Extract Televote vs Jury cleanly from their specific divs
                    tele_div = cols[4].find("div", class_="vtsoteju_1")
                    jury_div = cols[4].find("div", class_="vtsoteju_2")
                    
                    televote = tele_div.text.strip() if tele_div else ""
                    jury = jury_div.text.strip() if jury_div else ""
                    
                    # 3. Extract the real Running Order
                    running_order = cols[6].text.strip()
                    
                    grand_final_data.append({
                        "Year": year,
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
        # Look for the scoreboard table as defined in the HTML template
        matrix_table = soup.find("table", class_="scoreboard_table")
        
        if matrix_table:
            # We look for all table cells that have the 'data-to' and 'data-from' attributes
            point_cells = matrix_table.find_all("td", attrs={"data-to": True, "data-from": True})
            
            for cell in point_cells:
                points = cell.text.strip()
                # Only save it if actual points were given (ignore empty cells)
                if points.isdigit():
                    voting_matrix_data.append({
                        "Year": year,
                        "Receiving_Country": cell["data-to"],
                        "Giving_Country": cell["data-from"],
                        "Points": points
                    })

    # --- RESOURCE 3: Song Metadata ---
        info_div = soup.find("div", class_="voting_info")
        location_text = "Unknown"
        
        if info_div:
            for p in info_div.find_all("p"):
                # Para los años antiguos (2016-2021)
                if "Location:" in p.text:
                    # Cogemos lo que hay a la derecha de "Location:"
                    location_text = p.text.split("Location:")[1].split("\n")[0].strip()
                    break
                # Para los años nuevos (2022-2023)
                elif "Host city:" in p.text:
                    # Cogemos lo que hay a la derecha de "Host city:"
                    location_text = p.text.split("Host city:")[1].split("\n")[0].strip()
                    break
        
        song_metadata.append({
            "Year": year,
            "Host_Location": location_text
        })
                        
    except TimeoutException:
        print(f"Timeout waiting for elements on year {year}.")
        continue
    
    # Pause between requests to avoid overloading the server
    time.sleep(2)

driver.quit()

# Export data to CSV
print("Exporting data to CSV...")

df_final = pd.DataFrame(grand_final_data)
df_final.to_csv("grand_final_results.csv", index=False, encoding='utf-8')

df_matrix = pd.DataFrame(voting_matrix_data)
df_matrix.to_csv("voting_matrix.csv", index=False, encoding='utf-8')

df_meta = pd.DataFrame(song_metadata)
df_meta.to_csv("song_metadata.csv", index=False, encoding='utf-8')

print("Done! Files saved.")