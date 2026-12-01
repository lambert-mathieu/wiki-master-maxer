import os
import undetected_chromedriver as uc

URL = "https://www.wiki-masters.com/pulls"

PROFILE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chrome_profile")

def main():
    options = uc.ChromeOptions()
    options.add_argument(f"--user-data-dir={PROFILE_DIR}")

    driver = uc.Chrome(options=options)
    try:
        driver.get(URL)
        print("Opened:", driver.current_url)
        input("Press Enter to close the browser...")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
