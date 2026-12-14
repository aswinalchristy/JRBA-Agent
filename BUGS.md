# Bug Fix Report



## Five Debugging Fixes



### 1. `parse_tool_call()`



- **Problem:** Failed to parse nested JSON arguments.

- **Fix:** Used `JSONDecoder.raw_decode()` to parse the complete JSON object.

- **Test:** Nested JSON parsing test.



### 2. `trim_history()`



- **Problem:** Removed the system message during history trimming.

- **Fix:** Preserved the system message and the most recent messages.

- **Test:** History trimming test.



### 3. `should_stop()`



- **Problem:** Handled stop conditions incorrectly.

- **Fix:** Checks for missing tool calls and the maximum step limit.

- **Test:** Stop-condition tests.



### 4. `is_repeated_call()`



- **Problem:** Treated calls with different arguments as repeated.

- **Fix:** Compares both tool names and arguments.

- **Test:** Repeated-call tests with different order IDs.



### 5. `estimate_tokens()`



- **Problem:** Underestimated token counts.

- **Fix:** Uses `(len(text) + 3) // 4` to round estimates up.

- **Test:** Token boundary tests.



## Additional Function Verified



### `redact_phone()`



The original implementation already masked Indian mobile numbers correctly. I verified it using tests for mobile numbers, phone numbers inside text, and text without mobile numbers. No code change was required.



## Testing Summary



- Total tests: 22

- Passed: 22

- Failed: 0



All tests were executed using `python -m pytest -v`.


