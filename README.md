# cosine-software.github.io
Cosine public website

## Contact form

The contact form posts to the Python Azure Function in `contact-api/`. It runs
in the `cosine-contact-6168e666` Function App in `rg-cosine-contact-uks`.
Configure `SMTP_USER`, `SMTP_PASS` and `CONTACT_RECIPIENT` as Function App
environment variables; never commit credentials. Gmail SMTP uses port 465 by
default; `SMTP_HOST` and `SMTP_PORT` can be set for another provider.

The endpoint limits accepted delivery attempts to 30 per UTC day using Azure
Table Storage. Failed delivery attempts also count. This limits outgoing mail,
but is not a substitute for dedicated bot protection or an Azure spending
limit; the Azure resources may incur charges.

Deploy `contact-api/` as a Python 3.12 Azure Function with a remote build.
Test a real delivery after changing the endpoint or its settings, and update
the form action in `index.html` if the hostname changes.
