
import json
import os.path
import json
import requests
import time
import re
from copy import deepcopy
from datetime import datetime
from urllib.request import Request, urlopen
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException, ElementNotInteractableException
# from __future__ import print_function
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials







# For get the initial page results I could use 3 diferent options:
#     1. How endpoint is not being protected by token or proxy, use the endpoint directly.
#        https://seats.aero/_api/search_partial?min_seats=1&applicable_cabin=any&max_fees=40000&disable_live_filtering=false&date=2025-12-28&origins={IATA}&destinations={IATA}
#     2. Open the page with query paramas:
#        https://seats.aero/search?min_seats=1&applicable_cabin=any&additional_days=true&additional_days_num=14&max_fees=40000&disable_live_filtering=false&date=2025-12-28&origins={IATA}&destinations={IATA}
#     3. Open the page and use the scraper for set the input values
#        https://seats.aero/

# I will choose the second option for demonstrate the scraper work. however, first alternative (api) could be the most easy-quick way

driver = webdriver.Firefox()
date = ""
additional_days_info = ""
all_entries = []
SCOPES = ['https://www.googleapis.com/auth/drive.file']


def build_home_url(destination):
    print(destination)
    
    baseUrl = "https://seats.aero/search?min_seats=1&applicable_cabin=any&max_fees=40000&disable_live_filtering=false&date={date}&origins={origin}&destinations={destination}&additional_days={additional_days_info}"
    return baseUrl.format(date=date, origin=destination["origin"], destination=destination["destination"], additional_days_info=additional_days_info)


def build_detail_url(entry):
    destination = entry["data"]
    detailUrl = "https://seats.aero/_api/enrichment_modern/{}?m=1&min_seats=1&applicable_cabin=any&max_fees=40000&disable_live_filtering=false&date={}&origins={}&destinations={}&additional_days={}"
    return detailUrl.format(entry["detail_info_id"], date, destination["inputs_from"], destination["inputs_to"], additional_days_info)


def wait_table_load():
    
    table_found = False
    for i in range(1, 4):

        try:
        
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "[id^='DataTables'] tr td"))
            )
            
            table_found = True
            break
        
        except TimeoutException:
            table_found = False
        
    
    return table_found


def read_table_snapshot(driver):
    
    # I'm using this function for snapshoot for solve the StaleElementReferenceException problem.
    # Apparently, the HTML was changing so, the elements were not be accessible. This way fix that
    
    script = """
    const rows = Array.from(document.querySelectorAll("[id^='DataTables'] tbody tr"));
    return rows.map(r => {
        const col = Array.from(r.querySelectorAll('td'));
        return {
            departure_date: col[0] ? col[0].innerText.trim() : "",
            program:        col[2] ? col[2].innerText.trim() : "",
            inputs_from:    col[3] ? col[3].innerText.trim() : "",
            inputs_to:      col[4] ? col[4].innerText.trim() : "",
            info_id:        col[9].querySelector("button").getAttribute("data-row-id") 
        };
    });
    """
    return driver.execute_script(script)
    
    
def getAllowedPrograms():
    with open('programs.json', 'r') as file:
        return json.load(file)


def extract_leg_details(item):
    
    all_legs = []
    try:
        item.find_element(By.CSS_SELECTOR, ".d-flex.flex-wrap button:last-child").click()
    except ElementNotInteractableException:
        return {}
              
    card = WebDriverWait(item, 10).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "div.expandable-content .card.card-body"))
    )
    
    titles = card.find_elements(By.CSS_SELECTOR, "h5")
    body = card.find_elements(By.CSS_SELECTOR, "p")
    
    for leg in range(0, len(titles)):
        
        all_legs.append({
            "t": titles[leg].getAttribute("innerText"),
            "b": body[leg].getAttribute("innerText")
        })
        
    return True
    
    

def extract_detail_from_row(row_element):
    """
    row_element: dict obtenido por read_table_snapshot (contiene info básica e info_id)
    devuelve True si extrajo y agregó a all_entries, o False si falló
    """

    try:
        WebDriverWait(driver, 5).until(
            EC.invisibility_of_element_located((By.CSS_SELECTOR, ".modal.show .modal-dialog"))
        )
    except TimeoutException:
        try:
            driver.execute_script("document.querySelectorAll('.modal.show .modal-dialog button.btn-close')[0].click();")
            WebDriverWait(driver, 3).until(EC.invisibility_of_element_located((By.CSS_SELECTOR, ".modal.show .modal-dialog")))
        except Exception:
            print("El modal no se cerró")
            pass

    # encontrar y clickear el botón por data-row-id (se ejecuta en la página)
    try:
        
        WebDriverWait(driver, 10).until(EC.invisibility_of_element_located((By.CSS_SELECTOR, "div.modal-backdrop.fade")))
        
        btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "[data-row-id='{}']".format(row_element["info_id"])))
        )
        # driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
        btn.click()
    except Exception as e:
        raise ("No fue posible clickear el botón de \"más info\":", e)
        return False

    # Wait for the modal
    try:
        modal = WebDriverWait(driver, 10).until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, ".modal.show .modal-dialog"))
        )
    except TimeoutException:
        print("Modal detail-panel no apareció")
        return False

    try:
        WebDriverWait(modal, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".modal-body"))
        )
    except TimeoutException:
        pass

    # crear a safe copy of the object
    base = deepcopy(row_element)

    # get last_update
    try:
        last_update_elem = modal.find_elements(By.CSS_SELECTOR, ".modal-body .float-end span")
        if last_update_elem:
            base["last_updated"] = last_update_elem[0].text.strip()
    except Exception:
        pass

    # every card fly
    items = modal.find_elements(By.CSS_SELECTOR, ".card.flight-trip-card")

    for item in items:
        
        # duration
        elems = item.find_elements(By.CSS_SELECTOR, ".col-sm-4 .align-items-center span")
        base["duration"] = elems[0].get_attribute('innerText').strip() if elems else None

        # class
        elems = item.find_elements(By.CSS_SELECTOR, ".justify-content-between .text-end span.me-2")
        base["class"] = elems[0].get_attribute('innerText').strip() if elems else None

        # The stops can be in different elements
        direct = stops = None
        try:
            direct = item.find_element(By.CSS_SELECTOR, "span.badge.bg-success").get_attribute('innerText')
        except Exception:
            pass
        try:
            stops = item.find_element(By.CSS_SELECTOR, "span.badge.bg-primary").get_attribute('innerText')
        except:
            pass
        
        if direct == "Direct":
            # In case the badget cantains 'Direct'
            base["stops"] = 0
        elif stops:
            # In case the badget cantains a numeric value with a text, we get only the value
            base["stops"] = re.findall(r'\b\d+\b', stops)[0]
        else:
            base["stops"] = None

        # flight number
        elems = item.find_elements(By.CSS_SELECTOR, "span.flight-number-text")
        base["flight_number"] = elems[0].get_attribute('innerText').strip() if elems else ""

        # if "last_updated" not in base or not base["last_updated"]:
        #     elems = item.find_elements(By.CSS_SELECTOR, ".modal-body .float-end span")
        #     base["last_updated"] = elems[0].get_attribute('innerText').strip() if elems else None
           
        # print(item.get_attribute('innerHTML'))   
        points_price_raw = item.find_element(By.CSS_SELECTOR, "div.text-end").get_attribute('innerText')
        points = item.find_element(By.CSS_SELECTOR, "div.booking-options span.nowrap").get_attribute('innerText')
        points_program = item.find_element(By.CSS_SELECTOR, ".booking-program div").get_attribute('innerText')
        cash = item.find_element(By.CSS_SELECTOR, ".text-end .text-muted").get_attribute('innerText')
        cash_copay_amount = re.findall(r'\b\d+\.\d+\b', cash)
        cash_copay_currency = re.findall(r'\s\w{3}', cash)
        
        # print(points)
        # print(cash)
        # print(cash_copay_currency)
        # print(cash_copay_amount)
        
        
        base["points_price_raw"] = points + cash
        base["points_amount"] = re.findall(r'\b\d+\.\d+\b', points)[0]
        base["points_program_currency"] = points_program.replace('Book via ', '').strip()
        base["cash_copay_amount"] = cash_copay_amount[0] if len(cash_copay_amount) >= 1 else None
        base["cash_copay_currency"] = cash_copay_currency[0].strip() if len(cash_copay_currency) >= 1 else None
        base["cash_copay_raw"] = cash if base["cash_copay_currency"] != None else None
        
        # base["legs"].append(extract_leg_details(item))  
        
        all_entries.append(base)

    try:
        close_btns = modal.find_elements(By.CSS_SELECTOR, "button.btn-close, button.close")
        if close_btns:
            close_btns[0].click()
            WebDriverWait(driver, 5).until(EC.invisibility_of_element_located((By.CSS_SELECTOR, ".modal.show .modal-dialog")))
        else:
            time.sleep(0.3)
    except Exception:
        pass

    return True

        
    
def getEntries (url):

    driver.get(url=url)
    entries = []
    next_page = True
    allowedPrograms = getAllowedPrograms()
    
    while next_page:

        if not wait_table_load():
            raise "Table not loaded"
            
        rows = read_table_snapshot(driver)
        for row in rows:
            if row["program"] not in allowedPrograms:
                continue
            
            # print(row)
            detail = extract_detail_from_row(row)
            
            # entries.append(
            #     {
            #         "data" :{
            #             "inputs_from": row["inputs_from"],
            #             "inputs_to": row["inputs_to"],
            #             "program": row["program"],
            #             "departure_date": row["departure_date"],
            #         },
            #         "detail_info_id": row["info_id"]
            #     }
            # )
            
        # driver.implicitly_wait(10)
        try: 
            WebDriverWait(driver, 10).until(EC.invisibility_of_element_located((By.CSS_SELECTOR, "div.modal-backdrop.fade")))
            # WebDriverWait(driver, 10).until(EC.invisibility_of_element_located((By.CSS_SELECTOR, ".modal.show .modal-dialog")))
            next_button = driver.find_element(By.CSS_SELECTOR, "ul.pagination button:not([aria-disabled='true']).next")
            next_button.click()
        except NoSuchElementException:
            # There isn't a next page
            next_page = False

    return entries
           

def upload_json_to_drive(data, folder_id=None):
    """
    Guarda un dict/list como archivo JSON en Google Drive.
    
    data: dict/list con la información
    filename: nombre del archivo (ej: "data.json")
    folder_id: ID de la carpeta de Drive (opcional)
    """

    filename = re.sub(r"[^A-Za-z0-9\.]+", "_", "doc{}.json".format(datetime.now()))
    creds = None

    # Archivo token que almacena la sesión para no repetir login
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)

    # Si no hay credenciales válidas, hacer login con OAuth
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)

        # Guardar token para el futuro
        with open('token.json', 'w') as token:
            token.write(creds.to_json())

    # Crear cliente de Google Drive
    service = build('drive', 'v3', credentials=creds)

    # Crear JSON temporal
    temp_path = f"./{filename}"
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # Metadatos del archivo
    file_metadata = {
        'name': filename,
        'mimeType': 'application/json'
    }

    if folder_id:
        file_metadata['parents'] = [folder_id]

    media = MediaFileUpload(temp_path, mimetype='application/json')

    # Subir archivo a Drive
    file = service.files().create(
        body=file_metadata,
        media_body=media,
        fields='id'
    ).execute()

    print(f"Archivo subido correctamente. ID: {file.get('id')}")
    return file.get('id')




if __name__ == "__main__":
    date = input("Departure date in format yyyy-mm-dd: ")
    additional_days = input("Additional days? (y/n): ")


    if additional_days == "y":
        number_additional_days = input("Number of additional days: ")

        
    additional_days_info = "true&additional_days_num="+number_additional_days if (additional_days == "y") else "false"
        
    with open('destinations.json', 'r') as file:
        destinations = json.load(file)
        
    for destination in destinations:
        
        allEntries = getEntries(build_home_url(destination))
        upload_json_to_drive(all_entries)
        print(all_entries)
        # allEntriesWithDetail = getEntriesInfo(allEntries)
        
        
        
        
    
        