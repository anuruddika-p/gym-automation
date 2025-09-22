import logging
import os.path
import time
from datetime import datetime
import selenium.common
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select

#Constants
GYM_WEBSITE = "https://appbrewery.github.io/gym/"
USER_NAME = "test1"
USER_EMAIL = "test1@test.com"
USER_PASSWORD = "test@123!"
FILTER_BY_DATE = "week"
SELECTED_DATE = "thu"
SELECTED_TIME = "07:00 AM"
NEW_CLASSES_BOOKED = 0
NEW_CLASS_WAITLISTED = 0

BOOKING_STATES = [
    {"state" : "Waitlisted", "msg" : "Already on waitlisted "},
    {"state" : "Booked", "msg" : "Already booked "}
]

#Configuration of logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("Automating-gym.log")
    ]
)

#Setting Chrome profile
chrome_options = webdriver.ChromeOptions()
chrome_options.add_experimental_option("detach", True)
user_data_dir = os.path.join(os.getcwd(), "chrome_profile")
chrome_options.add_argument(f"--user-data-dir={user_data_dir}")

#Getiing web page
driver = webdriver.Chrome(options=chrome_options)
driver.get(GYM_WEBSITE)

wait = WebDriverWait(driver, 30)

def signin():
    '''
    locate email, password inputs
    send the user's email, password
    press submit button
    :return: none
    '''
    email = wait.until(EC.presence_of_element_located((By.ID, "email-input")))
    password = wait.until(EC.presence_of_element_located((By.ID, "password-input")))
    login_btn = wait.until(EC.element_to_be_clickable((By.ID, "submit-button")))
    logging.info("Entering user details...")
    email.send_keys(USER_EMAIL)
    password.send_keys(USER_PASSWORD)
    login_btn.click()
    logging.info("Login button clicked")

def register():
    '''
    locate register button
    locate name, email, password inputs
    check whether the email password filed empty or populated
    send user's name, email, password
    enter register button
    :return: None
    '''
    time.sleep(1)
    logging.info("Navigating to register page...")
    register_btn_element = wait.until(EC.element_to_be_clickable((By.ID, "toggle-login-register")))
    register_btn_element.click()
    logging.info("Successfully navigate to register page")
    name_input = wait.until(EC.presence_of_element_located((By.ID, "name-input")))
    email_input = wait.until(EC.presence_of_element_located((By.ID, "email-input")))
    password_input = wait.until(EC.presence_of_element_located((By.ID, "password-input")))
    register_btn = wait.until(EC.element_to_be_clickable((By.ID, "submit-button")))
    logging.info("Entering user details for register")
    name_input.clear()
    # Check and update email if necessary
    current_email = email_input.get_attribute("value")
    if current_email != USER_EMAIL:
        email_input.clear()
        logging.info(f"Sending email: {USER_EMAIL}")
        email_input.send_keys(USER_EMAIL)
    # Check and update password if necessary
    current_password = password_input.get_attribute("value")
    if current_password != USER_PASSWORD:
        password_input.clear()
        logging.info(f"Sending password: {USER_PASSWORD}")
        password_input.send_keys(USER_PASSWORD)
    name_input.send_keys(USER_NAME)
    register_btn.click()
    logging.info("Register button clicked")

def filter_by_date():
    '''
    finding day-filter dropdown and select user preferred date
    :return:
    '''
    try:
        logging.info("Filtering by date...")
        day_filter = wait.until(EC.presence_of_element_located((By.ID, "day-filter")))
        day_filter.click()
        day_select = Select(day_filter)
        day_select.select_by_value(FILTER_BY_DATE)
        day_filter.click()
        logging.info(f"Successfully filtered data for {FILTER_BY_DATE}")
    except (selenium.common.NoSuchElementException, Exception) as ex:
        logging.error(f"Error finding day-filter - {str(ex)}")

def normalize_time(time_string):
    '''
    get the time string, convert it to datetime object and format it and convert it to string
    :param time_string:
    :return:  parse_time : String
    '''
    try:
        parse_time = datetime.strptime(time_string, "%I:%M %p")
        return parse_time.strftime("%I:%M %p").lstrip("0")
    except ValueError:
        try:
            parse_time = datetime.strptime(time_string.replace(' ', ''), "%I:%M %p")
            return parse_time.strftime("%I:%M %p").lstrip("0")
        except ValueError:
            logging.error(f"Invalid time formate {time_string}")

def search_classes():
    '''search for classes on a given date/time
        :return a dict with classes info if found, else, none
    '''
    #Normalizing the selected time
    normalized_selected_time = normalize_time(SELECTED_TIME)
    if not normalized_selected_time:
        logging.error(f"Failed to normalize selected time: {SELECTED_TIME}")
        return None
    #find scheduled date
    try:
        class_scheduled_date = driver.find_element(By.CSS_SELECTOR, f"h2[id^='day-title-{SELECTED_DATE}']")
        if not class_scheduled_date:
            logging.error(f"No classes found for {SELECTED_DATE}")
            return None
        #find classes groups for the selected date
        classes = driver.find_elements(By.CSS_SELECTOR, f"div[id^='day-group-{SELECTED_DATE}']")
        day_group = classes[0]
        class_items = day_group.find_elements(By.CSS_SELECTOR, "div[id^='class-card']")
        if not class_items:
            logging.error(f"No class items found in day group for {SELECTED_DATE}")
            return None

        logging.info(f"Checking classes for {SELECTED_TIME}")
        for item in class_items:
            selected_class = item.find_element(By.CSS_SELECTOR, "h3[id^='class-name']")
            book_btn = item.find_element(By.CSS_SELECTOR, "button[id^='book-button']")
            raw_time = item.find_element(By.CSS_SELECTOR, "p[id^='class-time']")

            # normalize class time
            class_time = raw_time.text.replace('Time: ', '')
            normalized_class_time = normalize_time(class_time)

            #find matching class time with selected class time
            if normalized_class_time == normalized_selected_time:
                found_class_info = {
                    "class_date" : class_scheduled_date.text,
                    "class_name" : selected_class.text,
                    "class_time" : normalized_class_time,
                    "btn_element" : book_btn
                }
                return found_class_info

        logging.error(f"No matching classes found for {SELECTED_TIME} on {SELECTED_DATE}")
        return None

    except selenium.common.NoSuchElementException as ex:
        logging.error(f"Skipping incomplete classes: {str(ex)}")
        return None

def book_class(class_info):
    '''
    check whether the class is already booked
    if not book the class
    :param class_info:
    :return: None
    '''
    global NEW_CLASSES_BOOKED, NEW_CLASS_WAITLISTED
    #find user has already booked the class
    body = f"{class_info['class_name']} at {class_info['class_time']} on {class_info['class_date']}"
    is_booked = False
    for state in BOOKING_STATES:
        if class_info["btn_element"].text.strip() == state["state"].strip():
            logging.info(f"{state["msg"]} : {body}")
            is_booked = True
            break
    if not is_booked:
        logging.info(f"Attempting to book : {body}")
        if class_info["btn_element"].text.strip() == "Book Class":
            class_info["btn_element"].click()
            logging.info(f"Booked class - {body}")
            NEW_CLASSES_BOOKED += 1
        elif class_info["btn_element"].text.strip() == "Join Waitlist":
            class_info["btn_element"].click()
            NEW_CLASS_WAITLISTED +=1
            logging.info(f"Waitlisted Join - {body}")
        else:
            logging.info("Error in booking class")

def search_my_bookings():
    '''
    search for my booking page
    return list of booked classes and waitlisted classes
    :return: booked_classes_list -> list, waitlisted_classes_list->list
    '''
    try:
        my_booking_btn = wait.until(EC.element_to_be_clickable((By.ID, "my-bookings-link")))
        my_booking_btn.click()
        logging.info("Successfully navigated to my booking page")
        # ---------------Booked-classes------------------------#
        time.sleep(1)
        logging.info("Fetching booked classes")
        booked_classes = driver.find_elements(By.CSS_SELECTOR, "div[id^='booking-card-booking']")
        if not booked_classes:
            logging.error("No items found for booked class")
        booked_classes_list = []
        for item in booked_classes:
            booked_class_name = item.find_element(By.CSS_SELECTOR, "h3[id^='booking-class-name']")
            booked_date = item.find_element(By.TAG_NAME, "p")
            booked_class = {
                "class_name": booked_class_name.text,
                "date": booked_date.text.replace("When: ", "").rsplit(maxsplit=2)[0]
            }
            booked_classes_list.append(booked_class)
            logging.info(f"Successfully fetched {len(booked_classes_list)} booked classes")
        # ------------------Waitlisted-classes----------------#
        logging.info("Fetching waitlisted classes")
        waitlisted_classes = driver.find_elements(By.CSS_SELECTOR, "div[id^='waitlist-card']")
        if not waitlisted_classes:
            logging.error(f"No waitlisted items found")
        waitlisted_classes_list = []
        for item in waitlisted_classes:
            waitlisted_class_name = item.find_element(By.CSS_SELECTOR, "h3[id^='waitlist-class-name']")
            waitlisted_class_date = item.find_element(By.TAG_NAME, "p")
            waitlisted_class = {
                "class_name": waitlisted_class_name.text.rsplit(maxsplit=1)[0],
                "date": waitlisted_class_date.text.replace("When: ", "").rsplit(maxsplit=2)[0]
            }
            waitlisted_classes_list.append(waitlisted_class)
            logging.info(f"Successfully fetched {len(waitlisted_classes_list)} waitlisted classes")
        return booked_classes_list, waitlisted_classes_list
    except (Exception, selenium.common.NoSuchElementException, selenium.common.TimeoutException) as ex:
        logging.error(f"Error fetching items in my booking page: {str(ex)}")

def validate_booking(class_info, booked_class_list, waitlisted_class_list):
    '''
    validating whether the class booked/ waitlisted successfully
    :param class_info:
    :param booked_class_list:
    :param waitlisted_class_list:
    :return:None
    '''
    body = f"{class_info['class_name']} at {class_info['class_time']} on {class_info['class_date']}"
    logging.info(f"Validating booking {body}...")
    try:
        found_class = False
        if not found_class:
            for b in booked_class_list:
                logging.info(f"Checking in booked classes {b['class_name']}")
                if b["class_name"].strip() == class_info["class_name"].strip() and b["date"].replace(",","").strip() == class_info["class_date"].replace(",","").strip():
                    logging.info(f"Validated class - {body}")
                    found_class = True
                    break
        if not found_class:
            for w in waitlisted_class_list:
                logging.info(f"Checking in waitlisted classes {w['class_name']}")
                if w["class_name"].strip() == class_info["class_name"].strip() and w["date"].replace(",","").strip() == class_info["class_date"].replace(",","").strip():
                    logging.info(f"Validated waitlisted - {body}")
                    found_class = True
                    break
        if not found_class:
            logging.info("Error in validating - Booked/ Waitlisted class not found in my booking page")

    except (Exception, selenium.common.NoSuchElementException, selenium.common.TimeoutException) as ex:
        logging.error(f"Error validating booking: {str(ex)}")

def booking_summary(total_booked, total_waitlisted):
    print("----------------Summary-----------------")
    print(f"New class booked : {NEW_CLASSES_BOOKED}")
    print(f"New class waitlisted : {NEW_CLASS_WAITLISTED}")
    print("---------My Booking page Summary--------")
    print(f"Total booked classes : {total_booked}")
    print(f"Total waitlisted classes : {total_waitlisted}")

def main():
    try:
        logging.info("🔎 Searching for signin button")
        logging.info("Searching for login button")
        login_button = driver.find_element(By.ID, "login-button")
        login_button.click()
        logging.info("Successfully navigated to the login page")
        signin()
        time.sleep(1)
        error_msg = driver.find_elements(By.ID, "error-message")
        if error_msg:
            logging.info("Not a registered user.. Navigate to register page")
            register()
        class_schedule_page = wait.until(EC.presence_of_element_located((By.ID, "schedule-page")))
        if class_schedule_page:
            logging.info("Successfully logged in")
        else:
            logging.error("Error in login")
            driver.quit()
        filter_by_date()
        class_info = search_classes()
        book_class(class_info)
        booked_class_list, waitlisted_class_list = search_my_bookings()
        validate_booking(class_info, booked_class_list, waitlisted_class_list)
        total_booked = len(booked_class_list)
        total_waitlisted = len(waitlisted_class_list)
        booking_summary(total_booked, total_waitlisted)

    except selenium.common.NoSuchElementException as ex:
        logging.error(f"Error at {str(ex)}")
    except selenium.common.TimeoutException as ex:
        logging.error(f"Error at {str(ex)}")
    except (Exception, ValueError) as ex:
        logging.error(f"Error at {str(ex)}")

if __name__ == "__main__":
    main()