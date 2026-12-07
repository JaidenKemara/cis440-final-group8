from google.cloud import dlp_v2
P = "projects/cis440-final-group8/locations/us-central1"
c = dlp_v2.DlpServiceClient()
text = "Jeffrey Huynh SSN is 482-39-7156, born 04/02/1985, phone 206-555-0142, email jeff@example.com, card 4111 1111 1111 1111, has diabetes."
r = c.deidentify_content(request={"parent": P,
    "inspect_template_name": P + "/inspectTemplates/edhr-inspect",
    "deidentify_template_name": P + "/deidentifyTemplates/edhr-deid",
    "item": {"value": text}})
print("BEFORE:", text)
print("AFTER: ", r.item.value)
