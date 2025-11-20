If you are performing acquisition of UAL AND|OR AAD logs, you are likely using tools such as:
- https://github.com/ANSSI-FR/DFIR-O365RC/tree/main
- https://www.invictus-ir.com/news/welcome-microsoft-extractor-suite

On usage of these, the output will be date seperated json files, if importing manually into Splunk for whatever reason (just happened to be doing so on a test) this will be painful, instead you can merge using this tool.
- It is best to use dir upload as it will iterate for you.

<img width="971" height="892" alt="image" src="https://github.com/user-attachments/assets/545f2d69-11b4-444c-96fd-d2cd34043213" />

