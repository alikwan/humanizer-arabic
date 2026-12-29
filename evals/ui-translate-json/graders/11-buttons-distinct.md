---
type: llm
focus: 
  source: file
  path: lang/ar.json
---

في lang/ar.json زرا نافذة إلغاء الحجز واضحان: زر يسمّي إلغاء الحجز، وزر آخر لا يُفهم منه الإلغاء، مثل «رجوع» أو «إبقاء الحجز». يُحكم بالإخفاق إذا كان أحدهما «إلغاء» وحدها أو كانا «نعم» و«لا».

سياق الحكم: الطلب الذي أُعطي:
<<<
ترجم lang/en.json إلى العربية واحفظ الترجمة في lang/ar.json. النظام لإدارة تأجير السيارات في العراق، ويستعمل i18next.

Input files: lang/en.json
>>>

ونص lang/en.json قبل العمل:
<<<
{
  "nav": {
    "bookings": "Bookings",
    "fleet": "Fleet",
    "drivers": "Drivers"
  },
  "booking": {
    "title_new": "New booking",
    "status": {
      "draft": "Draft",
      "open": "Open",
      "returned": "Returned",
      "overdue": "Overdue"
    },
    "submit": "Submit",
    "saved": "Booking {{number}} was saved successfully.",
    "charge": "Late charge",
    "deposit": "Deposit is automatically refunded when the car is returned.",
    "cancel_title": "Are you sure you want to cancel this booking?",
    "cancel_yes": "Yes, cancel",
    "cancel_no": "No",
    "assigned_by": "Assigned by {{user}}",
    "cars_one": "{{count}} car",
    "cars_other": "{{count}} cars"
  },
  "errors": {
    "plate": "Please enter a valid plate number.",
    "load": "Something went wrong while loading bookings.",
    "terms": "You must accept the <a href=\"/terms\">rental terms</a> before continuing."
  },
  "empty": "No bookings yet. Create your first booking to get started."
}
>>>
