"""
Simple Test Executor - Runs Behave tests
"""
import os
import sys
import subprocess
import json
from pathlib import Path
from datetime import datetime

# Windows-specific constants for subprocess
if sys.platform == 'win32':
    # Windows creation flags
    CREATE_NEW_CONSOLE = 0x00000010  # Creates a new console window
    DETACHED_PROCESS = 0x00000008    # Detached process (no console)
    CREATE_NO_WINDOW = 0x08000000    # No window (don't use for GUI!)
else:
    CREATE_NEW_CONSOLE = 0
    DETACHED_PROCESS = 0
    CREATE_NO_WINDOW = 0


class TestExecutor:
    
    def __init__(self):
        self.features_dir = Path("features")
        self.steps_dir = self.features_dir / "steps"
        self.results_dir = Path("test_results")
        
    def execute_tests(self, feature_file_path, browser="chrome", headless=True):
        """Execute tests - OPTIMIZED for multiple scenarios"""
        try:
            # Ensure steps exist
            self._ensure_steps(feature_file_path)
            
            # OPTIMIZED: Count scenarios for better logging
            scenario_count = 0
            try:
                with open(feature_file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    scenario_count = content.count("Scenario:")
            except:
                pass
            
            # Setup
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            json_output = self.results_dir / f"behave_output_{timestamp}.json"
            allure_dir = self.results_dir / "allure-results"
            
            if scenario_count > 0:
                print(f"   Executing {scenario_count} scenario(s) from feature file")
            
            # Environment
            env = os.environ.copy()
            env['BROWSER'] = browser
            # CRITICAL: Ensure headless is explicitly set as string 'true' or 'false'
            # This ensures environment.py parses it correctly
            env['HEADLESS'] = 'true' if headless else 'false'
            env['PYTHONIOENCODING'] = 'utf-8'
            
            # CRITICAL DEBUG: Print headless value multiple times to verify
            print("="* 60)
            print(f"BROWSER: {browser.upper()}")
            print(f"HEADLESS PARAMETER: {headless} (type: {type(headless)})")
            print(f"HEADLESS ENV VAR: '{env['HEADLESS']}' (should be 'true' or 'false')")
            print("=" * 60)
            
            # Verify the setting
            if not headless:
                print(f"   ✓ VISIBLE MODE: HEADLESS env var set to 'false'")
                print(f"   ✓ Browser window SHOULD appear")
            else:
                print(f"   ✓ HEADLESS MODE: HEADLESS env var set to 'true'")
                print(f"   ✓ Browser window will NOT appear")
            
            # Command
            cmd = [
                sys.executable, '-m', 'behave',
                str(feature_file_path),
                '--format', 'json',
                '--outfile', str(json_output),
                '--format', 'allure_behave.formatter:AllureFormatter',
                '--outfile', str(allure_dir),
                '--format', 'pretty',
                '--no-capture',
                '--no-capture-stderr'
            ]
            
            print(f"Executing: {' '.join(cmd)}")
            
            # Configure subprocess execution
            # IMPORTANT: On Windows, we need to ensure GUI windows are visible
            # When headless=False, we need special handling to ensure browser window shows
            
            if not headless and sys.platform == 'win32':
                # For visible browser on Windows, we need special handling
                # The issue: subprocess.PIPE can interfere with GUI windows on Windows
                # Solution: Use temporary files for output instead of pipes
                print("   ✓ Starting browser in VISIBLE mode (Windows)")
                print("   ✓ Browser window should appear shortly...")
                print(f"   ✓ HEADLESS env var is: {env.get('HEADLESS', 'NOT SET')}")
                
                import tempfile
                
                # Create temporary files for stdout and stderr
                stdout_file = tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix='.txt')
                stderr_file = tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix='.txt')
                stdout_path = stdout_file.name
                stderr_path = stderr_file.name
                stdout_file.close()
                stderr_file.close()
                
                try:
                    # CRITICAL: On Windows, use NO special flags for visible browser
                    # DETACHED_PROCESS can prevent GUI windows from showing
                    # Instead, redirect output to files and let Windows handle GUI naturally
                    print("   ✓ Using file redirection (no special flags)")
                    print("   ✓ Browser window will open directly")
                    
                    # Open files for writing
                    stdout_handle = open(stdout_path, 'w', encoding='utf-8')
                    stderr_handle = open(stderr_path, 'w', encoding='utf-8')
                    
                    try:
                        # CRITICAL: Use NO creation flags - let Windows handle GUI naturally
                        # This ensures browser window appears properly
                        process = subprocess.Popen(
                            cmd,
                            env=env,
                            stdout=stdout_handle,
                            stderr=stderr_handle,
                            text=True,
                            creationflags=0  # NO special flags - allows GUI to show
                        )
                        
                        print("   ✓ Process started - browser window should appear now")
                        print("   ✓ Waiting for test execution to complete...")
                        
                        # Wait for completion - this blocks until process finishes
                        returncode = process.wait()
                        
                        print(f"   ✓ Test execution completed with return code: {returncode}")
                    finally:
                        # Close file handles
                        stdout_handle.close()
                        stderr_handle.close()
                    
                    # Read output files
                    with open(stdout_path, 'r', encoding='utf-8') as f:
                        stdout = f.read()
                    with open(stderr_path, 'r', encoding='utf-8') as f:
                        stderr = f.read()
                    
                    # Create result object similar to subprocess.run
                    class Result:
                        def __init__(self, returncode, stdout, stderr):
                            self.returncode = returncode
                            self.stdout = stdout
                            self.stderr = stderr
                    
                    result = Result(returncode, stdout, stderr)
                    
                finally:
                    # Clean up temp files
                    try:
                        os.unlink(stdout_path)
                        os.unlink(stderr_path)
                    except:
                        pass
            else:
                # For headless mode or non-Windows, use standard approach
                subprocess_kwargs = {
                    'env': env,
                    'stdout': subprocess.PIPE,
                    'stderr': subprocess.PIPE,
                    'text': True
                }
                
                if sys.platform != 'win32':
                    # On Unix/Linux, start new session for independence
                    subprocess_kwargs['start_new_session'] = True
                
                if not headless:
                    print("   ✓ Browser window will be visible - watch for Chrome window")
                    print("   ✓ Make sure server reload is DISABLED (check startup message)")
                    print("   ✓ Chrome will open in a separate window")
                
                # Run subprocess normally
                result = subprocess.run(cmd, **subprocess_kwargs)
            
            # Debug: Verify headless setting was passed correctly
            if not headless:
                print(f"\n   DEBUG: Headless mode = {headless}")
                print(f"   DEBUG: Environment HEADLESS = {env.get('HEADLESS', 'NOT SET')}")
                print(f"   DEBUG: If browser doesn't appear, check Chrome options in environment.py\n")
            
            # Extract results
            result_stdout = result.stdout or ""
            result_stderr = result.stderr or ""
            result_returncode = result.returncode
            
            # Generate report
            try:
                from tools.report_generator import ReportGenerator
                report_gen = ReportGenerator()
                report_path = report_gen.generate_report(json_output)
                print(f"Report: {report_path}")
            except Exception as e:
                print(f"Report error: {e}")
            
            return {
                'status': 'completed',
                'return_code': result_returncode,
                'stdout': result_stdout,
                'stderr': result_stderr
            }
            
        except Exception as e:
            return {'status': 'error', 'message': str(e), 'stdout': '', 'stderr': str(e)}
    
    def _ensure_steps(self, feature_file_path):
        """Ensure step definitions exist - NOTE: StepGenerator handles cleanup now"""
        # StepGenerator.generate_steps() now handles cleanup of old step files
        # This method is kept for backward compatibility but cleanup happens in StepGenerator
        feature_name = Path(feature_file_path).stem
        step_file = self.steps_dir / f"{feature_name}_steps.py"
        
        if step_file.exists():
            print(f"Steps found: {step_file}")
            return
        
        print(f"Creating fallback steps: {step_file}")
        self._create_fallback(step_file)
    
    def _create_fallback(self, step_file):
        """Create fallback step definitions"""
        
        # Ensure __init__.py
        init_file = self.steps_dir / "__init__.py"
        if not init_file.exists():
            init_file.write_text("")
        
        # Simple fallback code - NO complex f-strings!
        code = '''"""
Fallback Step Definitions
"""
from behave import given, when, then
from selenium.webdriver.common.by import By
import time


@given('the browser is open')
def step_browser_open(context):
    assert context.driver is not None
    print("   Browser ready")


@given('I navigate to "{url}"')
@when('I navigate to "{url}"')
def step_navigate(context, url):
    context.driver.get(url)
    time.sleep(1)
    print("   Navigated to: " + url)


@when('I navigate back')
@when('I go back')
def step_navigate_back(context):
    """Navigate back in browser history"""
    context.driver.back()
    time.sleep(1)
    print("   Navigated back")


@when('I click on the first search result')
@then('I click on the first search result')
@when('I click on the 1st search result')
@then('I click on the 1st search result')
def step_click_first_result(context):
    """Click on the first search result"""
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    
    try:
        selectors = [
            'a[data-testid*="result"]',  # DuckDuckGo
            'a.result__a',  # DuckDuckGo
            'div.result a',  # Generic
            'h2 a',  # Google-style
            'div.g a',  # Google
            'a[href*="http"]',  # Any link with URL
        ]
        
        result_link = None
        for selector in selectors:
            try:
                links = context.driver.find_elements(By.CSS_SELECTOR, selector)
                if links:
                    result_link = links[0]  # First result
                    break
            except:
                continue
        
        if not result_link:
            try:
                results_area = context.driver.find_element(By.CSS_SELECTOR, 'div.results, div#links, div[class*="result"]')
                result_link = results_area.find_element(By.TAG_NAME, 'a')
            except:
                result_link = context.driver.find_element(By.TAG_NAME, 'a')
        
        context.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", result_link)
        time.sleep(0.3)
        WebDriverWait(context.driver, 10).until(EC.element_to_be_clickable(result_link))
        result_link.click()
        time.sleep(1)
        print("   Clicked first search result")
    except Exception as e:
        raise Exception(f"Could not click first search result: {e}")


@when('I click on the second search result')
@then('I click on the second search result')
@when('I click on the 2nd search result')
@then('I click on the 2nd search result')
def step_click_second_result(context):
    """Click on the second search result"""
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    
    try:
        selectors = [
            'a[data-testid*="result"]',
            'a.result__a',
            'div.result a',
            'h2 a',
            'div.g a',
        ]
        
        result_link = None
        for selector in selectors:
            try:
                links = context.driver.find_elements(By.CSS_SELECTOR, selector)
                if len(links) >= 2:
                    result_link = links[1]  # Second result
                    break
            except:
                continue
        
        if not result_link:
            results_area = context.driver.find_element(By.CSS_SELECTOR, 'div.results, div#links')
            links = results_area.find_elements(By.TAG_NAME, 'a')
            if len(links) >= 2:
                result_link = links[1]
        
        context.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", result_link)
        time.sleep(0.3)
        WebDriverWait(context.driver, 10).until(EC.element_to_be_clickable(result_link))
        result_link.click()
        time.sleep(1)
        print("   Clicked second search result")
    except Exception as e:
        raise Exception(f"Could not click second search result: {e}")


@when('I click on the third search result')
@then('I click on the third search result')
@when('I click on the 3rd search result')
@then('I click on the 3rd search result')
def step_click_third_result(context):
    """Click on the third search result"""
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    
    try:
        selectors = [
            'a[data-testid*="result"]',
            'a.result__a',
            'div.result a',
            'h2 a',
            'div.g a',
        ]
        
        result_link = None
        for selector in selectors:
            try:
                links = context.driver.find_elements(By.CSS_SELECTOR, selector)
                if len(links) >= 3:
                    result_link = links[2]  # Third result
                    break
            except:
                continue
        
        if not result_link:
            results_area = context.driver.find_element(By.CSS_SELECTOR, 'div.results, div#links')
            links = results_area.find_elements(By.TAG_NAME, 'a')
            if len(links) >= 3:
                result_link = links[2]
        
        context.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", result_link)
        time.sleep(0.3)
        WebDriverWait(context.driver, 10).until(EC.element_to_be_clickable(result_link))
        result_link.click()
        time.sleep(1)
        print("   Clicked third search result")
    except Exception as e:
        raise Exception(f"Could not click third search result: {e}")


@when('I click on "{text}"')
def step_click(context, text):
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import StaleElementReferenceException, ElementNotInteractableException
    
    # Wait for page to be ready (minimal delay)
    time.sleep(0.3)
    
    element = None
    text_lower = text.lower()
    text_no_spaces = text_lower.replace(' ', '')
    
    # Strategy 1: Exact link text
    try:
        element = WebDriverWait(context.driver, 3).until(
            EC.element_to_be_clickable((By.LINK_TEXT, text))
        )
    except:
        # Strategy 2: Partial link text
        try:
            element = WebDriverWait(context.driver, 3).until(
                EC.element_to_be_clickable((By.PARTIAL_LINK_TEXT, text))
            )
        except:
            # Strategy 3: Case-insensitive XPath (contains match)
            try:
                xpath = f"//a[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{text_lower}')] | //button[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{text_lower}')] | //span[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{text_lower}')]/parent::a | //div[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{text_lower}')]/parent::a"
                element = WebDriverWait(context.driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
            except:
                # Strategy 4: aria-label, title, data-* attributes
                try:
                    xpath = f"//*[@aria-label[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{text_lower}')]] | //*[@title[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{text_lower}')]] | //*[@data-text[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{text_lower}')]]"
                    element = WebDriverWait(context.driver, 3).until(
                        EC.element_to_be_clickable((By.XPATH, xpath))
                    )
                except:
                    # Strategy 5: href attribute matching
                    try:
                        xpath = f"//a[contains(translate(@href, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{text_no_spaces}')] | //a[contains(translate(@href, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{text_lower}')]"
                        element = WebDriverWait(context.driver, 3).until(
                            EC.element_to_be_clickable((By.XPATH, xpath))
                        )
                    except:
                        # Strategy 6: CSS selector with partial class/id
                        try:
                            selectors = [
                                f'a[class*="{text_no_spaces}" i]',
                                f'button[class*="{text_no_spaces}" i]',
                                f'*[id*="{text_no_spaces}" i]',
                            ]
                            for selector in selectors:
                                try:
                                    element = WebDriverWait(context.driver, 2).until(
                                        EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                                    )
                                    break
                                except:
                                    continue
                        except:
                            raise Exception(f"Could not find clickable element with text: {text}")
    
    if not element:
        raise Exception(f"Could not find clickable element with text: {text}")
    
    # Scroll into view with smooth behavior
    try:
        context.driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", element)
        time.sleep(0.3)
    except:
        pass
    
    # Click with retry logic
    max_retries = 3
    for attempt in range(max_retries):
        try:
            # Wait for element to be clickable again (in case it moved)
            element = WebDriverWait(context.driver, 3).until(
                EC.element_to_be_clickable(element)
            )
            element.click()
            break
        except (StaleElementReferenceException, ElementNotInteractableException) as e:
            if attempt < max_retries - 1:
                # Re-find element
                try:
                    xpath = f"//a[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{text_lower}')] | //button[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{text_lower}')]"
                    element = WebDriverWait(context.driver, 3).until(
                        EC.element_to_be_clickable((By.XPATH, xpath))
                    )
                    time.sleep(0.2)
                except:
                    # Last resort: JavaScript click
                    context.driver.execute_script("arguments[0].click();", element)
                    break
            else:
                # Last attempt: JavaScript click
                context.driver.execute_script("arguments[0].click();", element)
                break
    
    time.sleep(0.8)  # Wait for navigation (optimized)
    print("   Clicked: " + text)


@when('I scroll down')
@then('I scroll down')
def step_scroll_down(context):
    context.driver.execute_script("window.scrollBy(0, 500);")
    time.sleep(0.5)
    print("   Scrolled down")


@when('I scroll up')
def step_scroll_up(context):
    context.driver.execute_script("window.scrollBy(0, -500);")
    time.sleep(0.5)
    print("   Scrolled up")


@when('I scroll to the bottom')
def step_scroll_bottom(context):
    context.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(0.5)
    print("   Scrolled to bottom")


@when('I scroll to the top')
def step_scroll_top(context):
    context.driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(0.5)
    print("   Scrolled to top")


@when('I search for "{text}"')
@when('I type "{text}" in the search box')
@when('I enter "{text}" in the search box')
def step_search(context, text):
    """Find search box and enter text with Enter key - Works for any website"""
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    
    # Wait for page to be ready (optimized)
    time.sleep(0.8)
    
    # Try to dismiss cookie consent or other modals that might block the search box
    try:
        # Common cookie consent button selectors
        cookie_selectors = [
            'button[id*="accept" i]',
            'button[class*="accept" i]',
            'button:contains("Accept")',
            'button:contains("I agree")',
            'button:contains("OK")',
            '#L2AGLb',  # Google's "Accept all" button
            'button[aria-label*="Accept" i]',
        ]
        for selector in cookie_selectors:
            try:
                cookie_btn = context.driver.find_element(By.CSS_SELECTOR, selector)
                if cookie_btn.is_displayed():
                    cookie_btn.click()
                    time.sleep(0.5)
                    break
            except:
                continue
    except:
        pass
    
    # Try multiple strategies to find search box
    search_box = None
    
    try:
        # COMPREHENSIVE search box selectors (20+ selectors for maximum compatibility)
        selectors = [
            'input[name="q"]',  # Google, YouTube, DuckDuckGo
            'textarea[name="q"]',  # Google sometimes uses textarea
            'input[name="search"]',  # GitHub, many sites
            'input[name="s"]',  # WordPress, GitHub
            'input[type="search"]',  # HTML5 search input
            'input[placeholder*="Search" i]',  # Placeholder contains "search" (case-insensitive)
            'input[placeholder*="search" i]',
            'textarea[placeholder*="Search" i]',
            'textarea[placeholder*="search" i]',
            'input[aria-label*="Search" i]',  # Aria-label contains "search"
            'input[aria-label*="search" i]',
            'textarea[aria-label*="Search" i]',
            'textarea[aria-label*="search" i]',
            'input[id*="search" i]',  # ID contains "search"
            'input[class*="search" i]',  # Class contains "search"
            '#searchInput',  # Wikipedia
            'input[name="query"]',
            'input[autocomplete="off"]',  # Google search box
            'input[autocomplete="on"]',
            'input[role="searchbox"]',
            'textarea[role="searchbox"]',
            'input[type="text"][maxlength]',  # Text inputs with maxlength (often search boxes)
        ]
        
        for selector in selectors:
            try:
                search_box = WebDriverWait(context.driver, 5).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                if search_box.is_displayed():
                    break
            except:
                continue
        
        if not search_box:
            # Fallback: any visible text input or textarea
            inputs = context.driver.find_elements(By.CSS_SELECTOR, 'input[type="text"], input:not([type]), textarea')
            for inp in inputs:
                try:
                    if inp.is_displayed() and inp.is_enabled():
                        search_box = inp
                        break
                except:
                    continue
    except Exception as e:
        raise Exception(f"Could not find search box: {e}")
    
    if not search_box:
        raise Exception("No search box found on page")
    
    # Scroll into view and click to focus
    try:
        context.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", search_box)
        time.sleep(0.3)
        search_box.click()
        time.sleep(0.2)
    except:
        pass
    
    # Clear and enter text (optimized for speed)
    try:
        search_box.clear()
        time.sleep(0.1)
        search_box.send_keys(text)
        time.sleep(0.2)
        search_box.send_keys(Keys.ENTER)
        # Wait for results with WebDriverWait (shorter timeout)
        try:
            WebDriverWait(context.driver, 3).until(
                lambda d: "search" in d.current_url.lower() or "q=" in d.current_url.lower() or len(d.find_elements(By.CSS_SELECTOR, 'div.g, a[data-testid*="result"], div.result')) > 0
            )
        except:
            pass  # Continue even if wait times out
        time.sleep(1.0)  # Reduced wait time
    except Exception as e:
        raise Exception(f"Error entering search text: {e}")
    
    print(f"   Searched for: {text}")


@when('I type "{text}" in the "{field}" field')
@when('I enter "{text}" in the "{field}" field')
@when('I enter "{text}" in "{field}"')
def step_type_in_field(context, text, field):
    """Type text in a specific field"""
    
    # Find the field
    field_element = None
    
    try:
        # Try by name
        field_element = context.driver.find_element(By.NAME, field)
    except:
        try:
            # Try by ID
            field_element = context.driver.find_element(By.ID, field)
        except:
            try:
                # Try by placeholder
                field_element = context.driver.find_element(By.CSS_SELECTOR, f'input[placeholder*="{field}" i]')
            except:
                try:
                    # Try by label text
                    label = context.driver.find_element(By.XPATH, f"//label[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{field.lower()}')]")
                    field_id = label.get_attribute('for')
                    if field_id:
                        field_element = context.driver.find_element(By.ID, field_id)
                except:
                    raise Exception(f"Could not find field: {field}")
    
    if not field_element:
        raise Exception(f"Field not found: {field}")
    
    # Clear and enter text
    field_element.clear()
    time.sleep(0.2)
    field_element.send_keys(text)
    time.sleep(0.3)
    print(f"   Entered '{text}' in {field}")


@when('I click on the search box')
@when('I click the search box')
@when('I find the search box')
def step_click_search_box(context):
    """Click on the search box to activate it"""
    
    selectors = [
        'input[name="q"]',
        'input[name="search"]',
        'input[name="s"]',
        'input[type="search"]',
        'input[placeholder*="Search" i]',
        'input[aria-label*="Search" i]',
        '#searchInput',
    ]
    
    for selector in selectors:
        try:
            search_box = context.driver.find_element(By.CSS_SELECTOR, selector)
            if search_box.is_displayed():
                search_box.click()
                time.sleep(0.5)
                print("   Clicked search box")
                return
        except:
            continue
    
    raise Exception("Could not find search box to click")


@when('I submit the search')
@when('I press Enter')
def step_submit_search(context):
    """Submit search by pressing Enter on active element"""
    from selenium.webdriver.common.keys import Keys
    
    # Find the currently focused element
    active = context.driver.switch_to.active_element
    active.send_keys(Keys.ENTER)
    time.sleep(1)
    print("   Submitted search")


@then('I should see the expected content')
@then('I should see "{content}"')
def step_verify(context, content=None):
    body = context.driver.find_element(By.TAG_NAME, "body")
    assert len(body.text.strip()) > 0
    
    if content:
        assert content.lower() in body.text.lower(), f"Expected content '{content}' not found"
        print(f"   Verified content: {content}")
    else:
        print("   Content verified")


@then('Verify the search results page loads')
@then('Verify search results appear')
@then('Verify the search results appear')
@then('Verify results page loads')
@then('Verify search results are displayed')
@then('I should see search results are displayed')
def step_verify_search_results(context):
    """Verify search results are displayed - Works for any website"""
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    
    # Wait for results to load (optimized)
    time.sleep(1.5)
    
    # Try multiple selectors for search results
    result_selectors = [
        'div.g',  # Google result container
        'div[data-ved]',  # Google result with data-ved
        'h3',  # Google result headings
        'div[data-sokoban-container]',  # Google results container
        'a[data-testid*="result"]',  # DuckDuckGo
        'a.result__a',  # DuckDuckGo
        'div.result a',  # Generic
        'h2 a',  # Google-style
        'div.g a',  # Google
        'a[href*="http"]',  # Any link with URL
    ]
    
    results = []
    for selector in result_selectors:
        try:
            elements = context.driver.find_elements(By.CSS_SELECTOR, selector)
            if len(elements) > 0:
                results = elements
                break
        except:
            continue
    
    # Fallback: check page content and URL
    if len(results) == 0:
        current_url = context.driver.current_url
        body = context.driver.find_element(By.TAG_NAME, "body")
        body_text = body.text
        
        # Check if we're on a search results page
        if "search" in current_url.lower() or "q=" in current_url.lower():
            if len(body_text.strip()) > 200:
                print("   Search results page loaded (content verified)")
                return
            else:
                assert False, "Search results page appears empty"
        else:
            assert False, f"No search results found. Current URL: {current_url}"
    
    print(f"   Search results verified ({len(results)} found)")


@then('Verify content is visible')
@then('Verify page content is visible')
def step_verify_content_visible(context):
    """Verify content is visible on page"""
    body = context.driver.find_element(By.TAG_NAME, "body")
    assert len(body.text.strip()) > 50, "Insufficient content on page"
    print("   Verified content is visible")
'''
        
        step_file.write_text(code, encoding='utf-8')
        print(f"Fallback created: {step_file}")


# Entry point
def execute_bdd_tests(feature_file_path, browser="chrome", headless=True):
    executor = TestExecutor()
    return executor.execute_tests(feature_file_path, browser, headless)


# CrewAI Tool
from crewai.tools import BaseTool


class TestExecutorTool(BaseTool):
    name: str = "Test Executor"
    description: str = "Execute BDD tests"
    
    def _run(self, feature_file_path: str, browser: str = "chrome", headless: bool = False) -> dict:
        return execute_bdd_tests(feature_file_path, browser, headless)

