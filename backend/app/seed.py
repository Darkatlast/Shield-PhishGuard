from .models import Template, TrainingModule

TRAINING_HTML = """
<h2>How to spot a phishing email</h2>
<ul>
<li><b>Check the sender.</b> Does the address really match the organisation it claims to be from?</li>
<li><b>Hover before you click.</b> Look at where a link actually goes.</li>
<li><b>Beware urgency.</b> "Act now" or "account suspended" messages are a classic pressure tactic.</li>
<li><b>Never enter credentials from an email link.</b> Open the site yourself instead.</li>
<li><b>Report it.</b> Use the report button or forward it to the security team.</li>
</ul>"""

TEMPLATE_HTML = """<p>Hi {{FirstName}},</p>
<p>We detected an unusual sign-in to your account. To keep your mailbox active, please
<a href="{{URL}}">verify your account</a> within 24 hours.</p>
<p>IT Service Desk</p>{{Tracker}}"""


def seed(db):
    if not db.query(TrainingModule).first():
        db.add(TrainingModule(title="Spotting phishing emails", content_html=TRAINING_HTML))
    if not db.query(Template).first():
        db.add(Template(name="Account verification (sample)", sender_name="IT Service Desk",
                        sender_email="it-helpdesk@example.test", subject="Action required: verify your account",
                        body_html=TEMPLATE_HTML, landing_form=True))
    db.commit()
