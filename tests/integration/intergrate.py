from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
import datetime
import time


def register_user():
    options = webdriver.ChromeOptions()
    # options.add_argument('--headless')
    driver = webdriver.Chrome(options=options)

    try:
        # Step 1: Register User
        driver.get('http://127.0.0.1:8000/register/')

        # Fill out the registration form
        first_name = driver.find_element(By.NAME, 'first_name')
        last_name = driver.find_element(By.NAME, 'last_name')
        email = driver.find_element(By.NAME, 'email')
        phone = driver.find_element(By.NAME, 'phone')
        password = driver.find_element(By.NAME, 'password')
        confirm_password = driver.find_element(By.NAME, 'confirm_password')

        first_name.send_keys('John')
        last_name.send_keys('Smite')
        email.send_keys('bivorih642@joeroc.com')
        phone.send_keys('85431212')
        password.send_keys('ThisisaVEryStr0ngPassword!')
        confirm_password.send_keys('ThisisaVEryStr0ngPassword!')

        # Submit the registration form
        submit_button = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        submit_button.click()

        # Step 2: Enter OTP for registration
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, 'otp'))
        )

        otp_input = driver.find_element(By.NAME, 'otp')
        otp_input.send_keys('999999')  # Use the fake OTP value

        # Submit the OTP form
        otp_submit_button = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        otp_submit_button.click()

        # Step 3: Verify OTP submission success
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'alert-success'))
        )
        print("OTP verification successful")

        # Step 4: Log in with the registered user
        driver.get('http://127.0.0.1:8000/login/')

        login_email = driver.find_element(By.NAME, 'email')
        login_password = driver.find_element(By.NAME, 'password')

        login_email.send_keys('bivorih642@joeroc.com')
        login_password.send_keys('ThisisaVEryStr0ngPassword!')

        # Submit the login form
        login_submit_button = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        login_submit_button.click()

        # Step 5: Enter OTP for login
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, 'otp'))
        )

        otp_input = driver.find_element(By.NAME, 'otp')
        otp_input.send_keys('123456')  # Use the fake OTP value for login

        # Submit the OTP form for login
        otp_submit_button = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        otp_submit_button.click()

        # Step 6: Verify login success by checking for "Book Table" link using href
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'a[href="/reservation/"]'))
        )
        print("Login successful")

        # Step 7: Go to the reservation page
        driver.get('http://127.0.0.1:8000/reservation/')

        time.sleep(3)

        # Step 8: Book a table
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, 'numberOfGuest'))
        )

        # Select number of guests
        number_of_guests = Select(driver.find_element(By.NAME, 'numberOfGuest'))
        number_of_guests.select_by_visible_text('3')

        # Set tomorrow's date
        reservation_date = driver.find_element(By.NAME, 'reservationDate')
        tomorrow_date = (datetime.date.today() + datetime.timedelta(days=1)).strftime('%d-%m-%Y')
        reservation_date.send_keys(tomorrow_date)

        # Select reservation time
        reservation_time = Select(driver.find_element(By.NAME, 'reservationTime'))
        reservation_time.select_by_visible_text('11:00 AM')

        time.sleep(3)


        # Submit the booking form
        book_now_button = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        book_now_button.click()

        # Step 9: Verify booking success
        WebDriverWait(driver, 10).until(
            EC.text_to_be_present_in_element((By.CLASS_NAME, 'messages'), 'Reservation created successfully.')
        )
        print("Table booking successful")

        # Step 10: Logout
        driver.get('http://127.0.0.1:8000/logout/')

        print("Logout successful")

        # Step 11: Log in with the Staff user
        driver.get('http://127.0.0.1:8000/login/')

        login_email = driver.find_element(By.NAME, 'email')
        login_password = driver.find_element(By.NAME, 'password')

        login_email.send_keys('a@a.com')
        login_password.send_keys('ThisisaVEryStr0ngPassword!')

        # Submit the login form
        login_submit_button = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        login_submit_button.click()

        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, 'otp'))
        )

        otp_input = driver.find_element(By.NAME, 'otp')
        otp_input.send_keys('123456')  # Use the fake OTP value for login

        # Submit the OTP form for login
        otp_submit_button = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        otp_submit_button.click()

        # Step 12: Check if user is staff
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'a[href="/reservation/staff_reservation/"]'))
        )
        print("Staff login successful")
        
        time.sleep(3)

        # go staff reservation
        driver.get('http://127.0.0.1:8000/reservation/staff_reservation/')
        
        # Wait for the reservations table to be present
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'table.table'))
        )
        
        time.sleep(3)

        # Find all the rows in the table
        rows = driver.find_elements(By.XPATH, '//table/tbody/tr')
        for row in rows:
            # Check if the row contains the name John Smite
            if 'John' in row.text and 'Smite' in row.text and 'Reserved' in row.text:
                # Find the input for the table number within this row
                table_number_input = row.find_element(By.NAME, 'table_number')
                table_number_input.send_keys('7')

                # Find the "Check in" button and click it
                check_in_button = row.find_element(By.XPATH, './/button[contains(text(), "Check in")]')
                check_in_button.click()

                print("Check-in process for John Smite initiated.")
                break
        else:
            print("No reservation found for John Smite with status 'Reserved'.")

    except Exception as e:
        print(f"An error occurred: {e}")

    # Keep the script running to keep the browser open
    input("Press Enter to close the browser...")

    # Close the browser after user input
    driver.quit()


register_user()