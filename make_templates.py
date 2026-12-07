from google.cloud import dlp_v2
P = "projects/cis440-final-group8/locations/us-central1"
TYPES = ["US_SOCIAL_SECURITY_NUMBER", "CREDIT_CARD_NUMBER", "DATE_OF_BIRTH",
         "PHONE_NUMBER", "EMAIL_ADDRESS", "MEDICAL_TERM"]
c = dlp_v2.DlpServiceClient()

c.create_inspect_template(request={"parent": P, "template_id": "edhr-inspect",
  "inspect_template": {"display_name": "EdHR inspect",
    "inspect_config": {"info_types": [{"name": t} for t in TYPES],
                       "min_likelihood": "POSSIBLE"}}})

c.create_deidentify_template(request={"parent": P, "template_id": "edhr-deid",
  "deidentify_template": {"display_name": "EdHR de-identify",
    "deidentify_config": {"info_type_transformations": {"transformations": [
      {"primitive_transformation": {"replace_with_info_type_config": {}}}]}}}})
print("Templates created")
