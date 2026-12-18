import csv
import time
import uuid
from datetime import datetime
from pathlib import Path

import win32com.client as win32


SENDER = "joseph.ramirez@autozone.com"
RECIPIENT = "josephesguapoa@gmail.com"

TOTAL_EMAILS = 10
CHECK_INTERVAL = 2
MAX_WAIT = 120
SEND_INTERVAL = 10

TEST_PREFIX = "VCB-EMAIL-TEST"

OUTPUT_FILE = (
    Path(__file__).resolve().parent
    / "outlook_reliability_results.csv"
)


outlook = win32.Dispatch("Outlook.Application")
session = outlook.GetNamespace("MAPI")

account = None

for acc in session.Accounts:
    if acc.SmtpAddress.lower() == SENDER.lower():
        account = acc
        break

if account is None:
    raise RuntimeError("Corporate Outlook account not found.")

sent_folder = account.DeliveryStore.GetDefaultFolder(5)

print("Account:", account.SmtpAddress)
print("Sent folder:", sent_folder.FolderPath)


run_id = uuid.uuid4().hex[:8]

results = []

print("\n================================")
print("OUTLOOK RELIABILITY TEST")
print("================================")

print("Run ID:", run_id)
print("Total emails:", TOTAL_EMAILS)
print("Maximum wait per email:", MAX_WAIT, "seconds")


def find_sent_message(subject):

    items = sent_folder.Items

    items.Sort("[SentOn]", True)

    for index, item in enumerate(items):

        if index >= 200:
            break

        try:
            if str(item.Subject) == subject:
                return True

        except Exception:
            continue

    return False


for number in range(1, TOTAL_EMAILS + 1):

    uid = f"{run_id}-{number:03d}"

    subject = f"{TEST_PREFIX} [{uid}]"

    print("\n--------------------------------")
    print(f"TEST {number}/{TOTAL_EMAILS}")
    print("--------------------------------")

    record = {
        "test_id": uid,
        "subject": subject,
        "submitted_at": "",
        "detected_at": "",
        "delay_seconds": "",
        "status": "PENDING",
        "error": ""
    }

    try:

        # Create message
        mail = outlook.CreateItem(0)

        mail.SendUsingAccount = account
        mail.DeleteAfterSubmit = False

        mail.To = RECIPIENT
        mail.Subject = subject

        mail.Body = (
            "Automated Outlook reliability test.\n\n"
            f"Run ID: {run_id}\n"
            f"Test ID: {uid}\n"
            f"Message: {number}/{TOTAL_EMAILS}"
        )

        # Save before sending
        mail.Save()

        print("Message saved.")

        # Submit message
        submitted_at = datetime.now()

        mail.Send()

        start_time = time.monotonic()

        record["submitted_at"] = submitted_at.isoformat(
            timespec="seconds"
        )

        print("Message submitted.")
        print("Checking Sent Items...")

        # Verify individual message
        found = False

        while time.monotonic() - start_time < MAX_WAIT:

            if find_sent_message(subject):

                detected_at = datetime.now()

                delay = time.monotonic() - start_time

                record["detected_at"] = detected_at.isoformat(
                    timespec="seconds"
                )

                record["delay_seconds"] = round(delay, 2)

                record["status"] = "FOUND"

                print(
                    f"SUCCESS: Found after {delay:.2f} seconds"
                )

                found = True
                break

            time.sleep(CHECK_INTERVAL)

        if not found:

            record["status"] = "TIMEOUT"

            print(
                f"TIMEOUT: Not found within {MAX_WAIT} seconds"
            )

    except Exception as error:

        record["status"] = "ERROR"
        record["error"] = str(error)

        print("ERROR:", error)

    results.append(record)

    # Save progress after each test
    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "test_id",
                "subject",
                "submitted_at",
                "detected_at",
                "delay_seconds",
                "status",
                "error"
            ]
        )

        writer.writeheader()
        writer.writerows(results)

    if number < TOTAL_EMAILS:

        print(
            f"Waiting {SEND_INTERVAL} seconds before next test..."
        )

        time.sleep(SEND_INTERVAL)



total = len(results)

found = sum(
    1 for record in results
    if record["status"] == "FOUND"
)

timeouts = sum(
    1 for record in results
    if record["status"] == "TIMEOUT"
)

errors = sum(
    1 for record in results
    if record["status"] == "ERROR"
)

delays = [
    float(record["delay_seconds"])
    for record in results
    if record["status"] == "FOUND"
]

print("\n================================")
print("FINAL TEST SUMMARY")
print("================================")

print("Total tests:", total)
print("Found in Sent Items:", found)
print("Timeouts:", timeouts)
print("Errors:", errors)

if total:
    print(
        f"Success rate: {found / total * 100:.1f}%"
    )

if delays:

    print(
        f"Average detection time: "
        f"{sum(delays) / len(delays):.2f} seconds"
    )

    print(
        f"Fastest detection: {min(delays):.2f} seconds"
    )

    print(
        f"Slowest detection: {max(delays):.2f} seconds"
    )

print("\nResults saved to:", OUTPUT_FILE)

print("\nTest completed.")