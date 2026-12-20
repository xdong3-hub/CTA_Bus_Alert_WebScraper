from urllib.request import urlopen, Request
from gazpacho import Soup
from bs4 import BeautifulSoup
import schedule 
import time 
import psycopg2
import re
from datetime import datetime

def breaks_santizer(reason):
    breaks_moved = [" " if char == '\xa0' else char for char in reason]
    sanitized_string = "".join(breaks_moved)
    return sanitized_string

def start_end_date_formatter(date_string):
    start_end = date_string.split("to ")
    if start_end[1] == "TBD":
        date_time = start_end[0]
        try: 
            datetime_obj = datetime.strptime(date_time, "%A, %B %d, %Y - %I:%M%S %p")
        except:
            datetime_obj = datetime.strptime(date_time, "%A, %B %d, %Y")
            date_string = datetime_obj.strftime("%Y-%m-%d")
            return (date_string, "TBD")
        else: 
            date_string = datetime_obj.strftime("%Y-%m-%d %H:%M:%S")
            return (date_string, "TBD")
    else:
        start_date = start_end[0]
        try:
            obj1 = datetime.strptime(start_date, "%A, %B %d, %Y - %I:%M%S %p")
        except:
            obj1 = datetime.strptime(start_date, "%A, %B %d, %Y")
            date_str1 = obj1.strftime("%Y-%m-%d")
            end_date = start_end[1]
            try:
                obj2 = datetime.strptime(start_date, "%A, %B %d, %Y - %I:%M%S %p")
            except:
                obj2 = datetime.strptime(start_date, "%A, %B %d, %Y")
                date_str2 = obj2.strftime("%Y-%m-%d")
                return (date_str1, date_str2)
            else:
                date_str2 = obj2.strftime("%Y-%m-%d %H:%M:%S")
                return (date_str1, date_str2)
        else: 
            date_str1 = obj1.strftime("%Y-%m-%d %H:%M:%S")
            end_date = start_end[1]
            try:
                obj2 = datetime.strptime(start_date, "%A, %B %d, %Y - %I:%M%S %p")
            except:
                obj2 = datetime.strptime(start_date, "%A, %B %d, %Y")
                date_str2 = obj2.strftime("%Y-%m-%d")
                return (date_str1, date_str2)
            else:
                date_str2 = obj2.strftime("%Y-%m-%d %H:%M:%S")
                return (date_str1, date_str2)  


def individual_alert_scraper(full_link):
    alert_container = []
    alert_container.append(full_link)
    req = Request(full_link, headers={'User-Agent': 'Mozilla/5.0'})
    html = urlopen(req).read()    
    soup = BeautifulSoup(html, features="html.parser")
    alert_type_html = soup.find('h1', attrs={'class': 'alert-detail-header title'})
    alert_type = alert_type_html.get_text()
    alert_container.append(alert_type)
    alert_bus_line_html = soup.find('div', attrs={'class': 'alert-line'})
    bus_line = alert_bus_line_html.get_text()
    alert_container.append(bus_line)
    duration_html = soup.find('div', attrs={'class': 'alert-detail-length'})
    duration = duration_html.get_text().strip()
    duration_cleaned = [char for char in duration if char != '\n' and char != '\r']
    duration_string = ''.join(duration_cleaned)
    start_date, end_date = start_end_date_formatter(duration_string)
    alert_container.append(start_date)
    alert_container.append(end_date)
    reason_html = soup.find('div', attrs={'class': 'alert-detail-section-wrapper', 'id': 'CT_Main_0_cache_phfulldescription'})
    reason = reason_html.get_text()
    cleaned_reason = ''
    reason_list = reason.split('\n')
    cleansed_reason_list = [breaks_santizer(r).strip('• ') for r in reason_list if r != "llow extra travel time"]
    # print(cleansed_reason_list)
    for r in cleansed_reason_list:
        if r != 'Full Description:' and r != 'Allow extra travel time.' and r != 'llow extra travel time.' and  r != '' and r[-1] != '\r':
            valid_reason = r.strip('MAP') + ' '
            cleaned_reason += valid_reason
    reason_string = cleaned_reason.strip()
    final_check = reason_string.split('llow extra travel time')
    if len(final_check) == 1:   
        alert_container.append(final_check[0])
    else:
        alert_container.append(final_check[0] + final_check[1])
    return alert_container

def batch_alert_scraper():
    weekly_alerts = []
    url = 'https://www.transitchicago.com/travel-information/bus-status/'
    main_soup = Soup.get(url)
    alerts_html = main_soup.find('a', attrs={'class': 'service-alert-link'})
    alert_links = [link.attrs['href'] for link in alerts_html]
    for link in alert_links:
        full_link = "https://www.transitchicago.com/" + link
        individual_alert = individual_alert_scraper(full_link)
        weekly_alerts.append(individual_alert)
    return weekly_alerts

'''
CREATE TABLE CTA_Bus_Service_Alerts (
ID INT, 
Alert_Link TEXT, 
Alert_Type TEXT, 
Bus_Route TEXT, 
Notice_Time DATETIME,
Change_End_Time DATETIME, 
Notes TEXT
);

'''
def database_manager():
    weekly_alerts = batch_alert_scraper()
    conn = psycopg2.connect("dbname=CTA_bus_alert_database")
    cur = conn.cursor()
    for id in range(len(weekly_alerts)):
        ID = id + 1
        link = weekly_alerts[id][0]
        already_entered = cur.execute("SELECT Alert_Link FROM CTA_Bus_Service_Alerts WHERE Alert_Link = %s", (link,))
        if already_entered is None:
            change_end_time = weekly_alerts[id][4]
            if change_end_time == 'TBD':
                cur.execute(
                    """
                    INSERT INTO CTA_Bus_Service_Alerts (ID, Alert_Link, Alert_Type, Bus_Route, Notice_Time, Change_End_Time, Notes)
                    VALUES(%s, %s, %s, %s, %s, %s, %s);
                    """,
                    (ID, link, weekly_alerts[id][1], weekly_alerts[id][2], weekly_alerts[id][3], None, weekly_alerts[id][5])
                )
            else:
                cur.execute(
                    """
                    INSERT INTO CTA_Bus_Service_Alerts (ID, Alert_Link, Alert_Type, Bus_Route, Notice_Time, Change_End_Time, Notes)
                    VALUES(%s, %s, %s, %s, %s, %s, %s);
                    """,
                    (ID, link, weekly_alerts[id][1], weekly_alerts[id][2], weekly_alerts[id][3], change_end_time, weekly_alerts[id][5])
                )
    conn.commit()
    cur.close()
    conn.close()
    print("=" * 40)
    print("Scraped Data Inserted Successfully.")
    print("=" * 40)

def main():

    schedule.every(1).week.do(database_manager)
    while True:
        try:
            schedule.run_pending()
        except Exception as e:
            my_alert_fctn(f"Scheduler Failed, {e}") 
        next_run_interval = (schedule.next_run - datetime.datetime.now()).total_seconds()
        time.sleep(next_run_interval)

if __name__=="__main__":
    main()
