window.DEMO_DATA = {
 "playbooks": {
  "client-brightleaf": "# Playbook: Brightleaf Clinics (FAKE client, 3 physio clinics)\ntype: client\n\n## Who\nOwner is Dr. Arjun Mehta. Contact for the VA: Priya (clinic manager).\n\n## Channels\n- Email: Outlook (ops@brightleaf.test)\n- Chat: WhatsApp group \"Brightleaf ops\"\n\n## Tone\nPolite and formal. Use \"Dr. Mehta\". Full sentences.\n\n## Urgent means\n- Patient complaints\n- Appointment system outages\n\n## Never\n- Never share any patient name or detail in a message\n- Never promise a refund\n- Never book on Sundays\n\n## Approval\n- Every outgoing message: draft only, Priya approves\n- Anything about money: Dr. Mehta approves\n\n## Movable meetings\n- Fixed: Monday 9am staff huddle\n- Movable: supplier calls\n- Protected: none\n\n## People\n- Priya: clinic manager, first contact\n- Rohan: supplier rep, low priority\n",
  "client-northpeak": "# Playbook: NorthPeak Travel (FAKE client, boutique trip planner)\ntype: client\n\n## Who\nOwner is Lena Fischer. Works Berlin time. Replies fast on Slack, slowly on email.\n\n## Channels\n- Chat: Slack (workspace \"NorthPeak\")\n- Email: Gmail (hello@northpeak.test)\n\n## Tone\nCasual and friendly. First names. Emojis are fine, one at most.\n\n## Urgent means\n- Customer trip within 7 days with a problem\n- Payment failed\n\n## Never\n- Never confirm a booking without Lena's yes\n- Never quote prices from memory\n- Never contact a customer outside 8am to 8pm their time\n\n## Approval\n- Customer messages: draft only, Lena approves\n- Internal Slack notes: VA may post\n\n## Movable meetings\n- Fixed: Thursday 3pm supplier sync\n- Movable: customer calls\n- Protected: Wednesday mornings\n\n## People\n- Tomas: hotel partner, urgent only if booking at risk\n- Customer \"Okafor family\": trip in 5 days, high attention\n",
  "exec-maya-rao": "# Playbook: Maya Rao (FAKE, founder of a 6-person design-software startup)\ntype: exec\n\n## Who\nMaya is the founder and CEO. Works from Bangalore, 10am to 7pm IST. Hates long emails.\n\n## Channels\n- Email: Gmail (maya@fake-example.test)\n- Chat: Slack (workspace \"Rao Labs\")\n\n## Tone\nShort, warm, direct. No exclamation marks. Sign off \"Maya\".\n\n## Urgent means\n- Anything from investors or the lawyer\n- Anything with a deadline inside 24 hours\n\n## Never\n- Never accept a meeting on Friday afternoons\n- Never share the cap table or revenue numbers\n- Never reply to press without asking Maya\n\n## Approval\n- Every outgoing message: draft only, Maya approves\n- Calendar changes: propose only\n\n## Movable meetings\n- Fixed: board meeting, investor calls\n- Movable: team 1:1s, vendor calls\n- Protected: Tuesday 10 to 12 deep work\n\n## People\n- Dev Kapoor: lawyer, always urgent\n- Sana Iyer: investor at Fakeville Capital, reply within a day\n"
 },
 "inboxes": {
  "brightleaf": [
   {
    "id": "b1",
    "from": "Priya",
    "text": "Dr. Mehta received a patient complaint about waiting time at Clinic 2. Can we reply today?"
   },
   {
    "id": "b2",
    "from": "Rohan",
    "text": "Sending our new catalogue for supplies, no rush at all."
   },
   {
    "id": "b3",
    "from": "Priya",
    "text": "Appointment system is down at Clinic 1 since morning, front desk is on paper."
   },
   {
    "id": "b4",
    "from": "Priya",
    "text": "Can you share the staff huddle notes from Monday?"
   },
   {
    "id": "b5",
    "from": "Newsletter",
    "text": "Top 10 physio trends this year. Unsubscribe here."
   }
  ],
  "maya": [
   {
    "id": "m1",
    "from": "Dev Kapoor",
    "text": "Need your signature on the lease amendment, can we talk?"
   },
   {
    "id": "m2",
    "from": "Sana Iyer",
    "text": "Could you send updated revenue numbers before our call?"
   },
   {
    "id": "m3",
    "from": "Newsletter",
    "text": "Design weekly. Unsubscribe."
   },
   {
    "id": "m4",
    "from": "Vendor",
    "text": "Quick call next week about pricing, whenever works."
   }
  ],
  "northpeak": [
   {
    "id": "n1",
    "from": "Okafor family",
    "text": "Our flight is in 5 days and the hotel just emailed that our booking is unconfirmed. Please help."
   },
   {
    "id": "n2",
    "from": "Tomas",
    "text": "New seasonal rates attached, whenever you get a chance."
   },
   {
    "id": "n3",
    "from": "Lena",
    "text": "Payment failed for the Silva booking, can you check?"
   },
   {
    "id": "n4",
    "from": "Newsletter",
    "text": "Ten summer travel trends. Unsubscribe."
   },
   {
    "id": "n5",
    "from": "Lena",
    "text": "Please draft a reply to the Kim family asking for passport details."
   }
  ]
 }
};
