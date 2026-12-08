import unicodedata

from email_validator import EmailNotValidError, validate_email
from flask_wtf import FlaskForm
from wtforms import EmailField, PasswordField, StringField
from wtforms.validators import DataRequired, EqualTo, InputRequired, Length, ValidationError


def normalize_email(value):
    return validate_email(value, check_deliverability=False).normalized.casefold()


def valid_email(form, field):
    try:
        field.data = normalize_email(field.data)
    except EmailNotValidError:
        raise ValidationError("Enter a valid email address.") from None
    if len(field.data) > 254:
        raise ValidationError("Email must contain at most 254 characters.")


def strip_text(value):
    return value.strip() if value is not None else value


def valid_name(form, field):
    if any(unicodedata.category(character) == "Cc" for character in field.data):
        raise ValidationError("Enter a name without control characters.")


def strong_password(form, field):
    value = field.data
    if value.isspace() or len(set(value)) < 5:
        raise ValidationError("Use a less repetitive password or passphrase.")


class LoginForm(FlaskForm):
    email = EmailField("Email address", [DataRequired(), Length(max=254), valid_email],
                       filters=[strip_text])
    password = PasswordField("Password", [InputRequired(), Length(max=128)])


class RegistrationForm(FlaskForm):
    full_name = StringField("Full name", [DataRequired(), Length(max=120), valid_name],
                            filters=[strip_text])
    email = EmailField("Email address", [DataRequired(), Length(max=254), valid_email],
                       filters=[strip_text])
    password = PasswordField("Password", [InputRequired(), Length(min=15, max=128), strong_password])
    confirm_password = PasswordField("Confirm password", [
        InputRequired(), Length(max=128), EqualTo("password", message="The passwords must match."),
    ])
