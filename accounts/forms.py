from django import forms


class LoginForm(forms.Form):
    username = forms.CharField(
        label="Benutzername",
        max_length=150,
        widget=forms.TextInput(attrs={
            'placeholder': 'Benutzername',
            'class': 'form-control',
            'autocomplete': 'username',
            'autofocus': True,
        })
    )
    password = forms.CharField(
        label="Passwort",
        max_length=256,
        strip=False,
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Passwort',
            'class': 'form-control',
            'autocomplete': 'current-password',
        })
    )
