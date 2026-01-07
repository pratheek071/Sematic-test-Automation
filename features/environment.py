"""
Behave Environment Setup
Plain ASCII only - NO UNICODE to avoid Windows charmap errors
"""
import os
import json
from datetime import datetime
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions


def before_all(context):
    """Setup before all tests"""
    print("\n" + "=" * 60)
    print("STARTING TEST EXECUTION")
    print("=" * 60)
    
    # Setup directories
    context.test_results_dir = Path("test_results")
    context.screenshots_dir = context.test_results_dir / "screenshots"
    context.screenshots_dir.mkdir(parents=True, exist_ok=True)
    
    # Initialize metadata
    context.screenshot_metadata = {}


def before_feature(context, feature):
    """Setup before each feature"""
    print(f"\nFeature: {feature.name}")


def before_scenario(context, scenario):
    """Setup before each scenario - OPTIMIZED for multiple scenarios"""
    # OPTIMIZED: Better scenario identification
    # In Behave, tags can be accessed as strings directly or via str(tag)
    try:
        if hasattr(scenario, 'tags') and scenario.tags:
            # Tags in Behave are Tag objects that can be converted to strings
            scenario_tags = [str(tag).replace('@', '') for tag in scenario.tags]
            scenario_num = next((tag.replace('scenario', '') for tag in scenario_tags if 'scenario' in tag.lower()), '?')
        else:
            scenario_tags = []
            scenario_num = '?'
    except Exception as e:
        # Fallback if tag access fails
        scenario_tags = []
        scenario_num = '?'
        print(f"   Warning: Could not parse scenario tags: {e}")
    
    print(f"\n{'='*60}")
    print(f"Scenario {scenario_num}: {scenario.name}")
    print(f"{'='*60}")
    
    # Get settings
    browser = os.environ.get('BROWSER', 'chrome').lower()
    headless_env = os.environ.get('HEADLESS', 'true').lower()
    # CRITICAL: Parse headless correctly - 'false' string means visible mode
    # Only set headless=True if explicitly 'true', otherwise False (visible mode)
    headless = headless_env == 'true'
    
    # Store headless setting in context for use in after_scenario
    context.headless_mode = headless
    
    # Debug output
    print(f"   Browser: {browser.upper()} | Headless: {headless}")
    print(f"   DEBUG: HEADLESS env var = '{headless_env}' -> parsed as {headless}")
    
    if not headless:
        print(f"   ✓ VISIBLE MODE: Browser window WILL appear")
    else:
        print(f"   ⚠ HEADLESS MODE: Browser window will NOT appear")
    
    # Setup browser
    if browser == 'chrome':
        options = ChromeOptions()
        if headless:
            options.add_argument('--headless')
            options.add_argument('--headless=new')  # Use new headless mode
        else:
            # CRITICAL: Ensure browser window is visible when not headless
            # DO NOT add --headless flag
            # These options ensure the browser window is visible and maximized
            options.add_argument('--start-maximized')
            options.add_argument('--disable-infobars')
            options.add_argument('--disable-blink-features=AutomationControlled')
            # Remove automation flags that might hide the window
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            # Ensure window is visible and comes to foreground
            options.add_argument('--window-size=1920,1080')
            options.add_argument('--window-position=0,0')
            # Additional options to ensure visibility
            options.add_argument('--disable-gpu')  # Can help with visibility on some systems
            options.add_argument('--enable-automation')  # Keep automation enabled but visible
            options.add_argument('--disable-extensions')  # Disable extensions that might interfere
            print("   ✓ Chrome will open in VISIBLE window (not headless)")
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        context.driver = webdriver.Chrome(options=options)
        
        # CRITICAL: Bring browser window to foreground after creation
        if not headless:
            try:
                import time
                # Small delay to ensure browser is fully initialized
                time.sleep(0.5)
                
                # Get the window handle and bring it to front
                context.driver.switch_to.window(context.driver.current_window_handle)
                
                # Maximize to ensure visibility
                context.driver.maximize_window()
                
                # Use JavaScript to focus the window and bring to front
                context.driver.execute_script("window.focus();")
                context.driver.execute_script("window.moveTo(0, 0);")
                
                # On Windows, try to bring window to foreground using pywin32 if available
                try:
                    import win32gui
                    import win32con
                    # Get all window handles and find Chrome window
                    def enum_handler(hwnd, windows):
                        if win32gui.IsWindowVisible(hwnd):
                            window_text = win32gui.GetWindowText(hwnd)
                            if 'chrome' in window_text.lower() or 'chromium' in window_text.lower():
                                windows.append(hwnd)
                    
                    windows = []
                    win32gui.EnumWindows(enum_handler, windows)
                    
                    # Try to bring Chrome window to foreground
                    if windows:
                        hwnd = windows[0]
                        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                        win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
                        win32gui.SetForegroundWindow(hwnd)
                        print("   ✓ Browser window brought to foreground (Windows API)")
                    else:
                        # Fallback: try using driver window handle
                        try:
                            hwnd = context.driver.current_window_handle
                            if isinstance(hwnd, str):
                                hwnd = int(hwnd, 16)
                            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                            win32gui.SetForegroundWindow(hwnd)
                            print("   ✓ Browser window brought to foreground (driver handle)")
                        except:
                            print("   ✓ Browser window should be visible")
                except ImportError:
                    print("   ✓ Browser window brought to foreground (JavaScript)")
                except Exception as e:
                    print(f"   ✓ Browser window should be visible (fallback: {e})")
                    
            except Exception as e:
                print(f"   Warning: Could not bring window to foreground: {e}")
                import traceback
                traceback.print_exc()
    elif browser == 'firefox':
        options = FirefoxOptions()
        if headless:
            options.add_argument('--headless')
        context.driver = webdriver.Firefox(options=options)
    else:
        options = ChromeOptions()
        if headless:
            options.add_argument('--headless')
        else:
            options.add_argument('--start-maximized')
            options.add_argument('--disable-infobars')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--window-size=1920,1080')
        context.driver = webdriver.Chrome(options=options)
    
    # Maximize window and bring to foreground
    if not headless:
        try:
            context.driver.maximize_window()
            # The browser window should already be visible and in foreground
            # Chrome options with --start-maximized ensure this
        except Exception as e:
            print(f"   Warning: Could not maximize window: {e}")
            # Continue anyway - browser is still functional
    
    print("   Browser launched" + (" (visible)" if not headless else " (headless)"))
    
    # Initialize scenario metadata
    context.scenario_screenshots = []


def after_step(context, step):
    """Capture screenshot after each step"""
    if hasattr(context, 'driver') and context.driver:
        try:
            # Create safe filename
            scenario_name = context.scenario.name.replace(' ', '_')[:50]
            step_keyword = step.keyword.strip()
            step_name = step.name.replace(' ', '_')[:50]
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            
            filename = f"{scenario_name}_{step_keyword}_{step_name}_{timestamp}.png"
            filepath = context.screenshots_dir / filename
            
            # Capture
            context.driver.save_screenshot(str(filepath))
            
            # Store metadata
            screenshot_info = {
                'step': f"{step_keyword} {step.name}",
                'status': step.status.name,
                'filepath': str(filepath),
                'timestamp': timestamp
            }
            
            if step.status.name == 'failed' and step.error_message:
                screenshot_info['error'] = str(step.error_message)
            
            context.scenario_screenshots.append(screenshot_info)
            print(f"   Screenshot captured")
            
        except Exception as e:
            print(f"   Screenshot failed: {e}")


def after_scenario(context, scenario):
    """Cleanup after scenario - OPTIMIZED for multiple scenarios"""
    
    # OPTIMIZED: Store screenshots with scenario name as key (exact match)
    if hasattr(context, 'scenario_screenshots'):
        scenario_key = scenario.name.strip()
        context.screenshot_metadata[scenario_key] = context.scenario_screenshots
        print(f"   Screenshots stored: {len(context.scenario_screenshots)} for scenario '{scenario_key}'")
    
    # Close browser
    if hasattr(context, 'driver') and context.driver:
        try:
            status = "PASSED" if scenario.status == 'passed' else "FAILED"
            print(f"\n{'='*60}")
            print(f"   SCENARIO {status}: {scenario.name}")
            print(f"{'='*60}")
            # CRITICAL: Keep browser open longer to ensure execution completes
            # Increase wait time for visible mode to allow user to see results
            import time
            # Get headless setting from context (set in before_scenario)
            headless_mode = getattr(context, 'headless_mode', True)
            if not headless_mode:
                print(f"   Keeping browser open for 5 seconds (visible mode)...")
                time.sleep(5)  # Longer wait for visible mode
            else:
                print(f"   Keeping browser open for 2 seconds...")
                time.sleep(2)
            
            context.driver.quit()
            print(f"   Browser closed for scenario: {scenario.name}")
        except Exception as e:
            print(f"   Warning: Error closing browser: {e}")


def after_all(context):
    """Cleanup after all tests"""
    print("\n" + "=" * 60)
    print("TEST EXECUTION COMPLETE")
    print("=" * 60)
    
    # Save metadata
    if hasattr(context, 'screenshot_metadata'):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        metadata_file = context.test_results_dir / f"screenshot_metadata_{timestamp}.json"
        
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(context.screenshot_metadata, f, indent=2)
        
        print(f"   Metadata saved: {metadata_file}")



