Bug Fix Report



Six Debugging Fixes



1\. parse\_tool\_call()

Problem: Fails to parse nested JSON arguments.

Fix: Used JSONDecoder.raw\_decode() to parse the complete JSON object.

Test: Nested JSON test.



2\. trim\_history()

Problem: Removes the system message during history trimming.

Fix: Preserved the system message and recent messages.

Test: History test.



3\. should\_stop()

Problem: Handles stop conditions incorrectly.

Fix: Checks missing tool calls and maximum steps.

Test: Stop-condition tests.



4\. is\_repeated\_call()

Problem: Treats calls with different arguments as repeated.

Fix: Compares tool names and arguments.

Test: Different order ID tests.



5\. estimate\_tokens()

Problem: Underestimates token counts.

Fix: Uses (len(text) + 3) // 4.

Test: Token boundary tests.



6\. redact\_phone()

Problem: Does not correctly hide mobile numbers.

Fix: Masks the first six digits and keeps the last four visible.

Test: Phone masking tests.



Testing Summary

Total tests: 22

Passed: 22

Failed: 0



