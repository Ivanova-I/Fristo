from django import forms

from .models import Letter


class LetterForm(forms.ModelForm):
    class Meta:
        model = Letter
        fields = ["title", "sender", "received_on", "respond_by",
                  "responded_on", "status", "notes", "contracts"]
        widgets = {
            "received_on": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "respond_by": forms.DateInput(attrs={"type": "date"},format="%Y-%m-%d"),
            "responded_on": forms.DateInput(attrs={"type": "date"},format="%Y-%m-%d"),
            "contracts": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user")
        super().__init__(*args, **kwargs)

        self.fields["contracts"].queryset = user.contracts.all()

        if self.instance.pk:
            self.fields["received_on"].disabled = True