"""Admin-only escape hatches; never import these from application workflows."""
from contextlib import contextmanager
from types import MethodType


@contextmanager
def agency_name_override(instance):
    """Preserve the name entered by a superuser during model validation/save."""
    method = '_generate_name_for_city_change'
    previous = instance.__dict__.get(method)
    setattr(instance, method, MethodType(lambda self: False, instance))
    try:
        yield
    finally:
        if previous is None:
            delattr(instance, method)
        else:
            setattr(instance, method, previous)


@contextmanager
def inactive_agency_override(instance):
    """Allow inactive assignments, retaining the role/agency consistency rules."""
    from django.core.exceptions import ValidationError

    def validate(user):
        if user.role == user.Role.AGENT and not user.agency_id:
            raise ValidationError({'agency': 'An agent must belong to an agency.'})
        if user.role != user.Role.AGENT and user.agency_id:
            raise ValidationError({'agency': 'Only agents may belong to an agency.'})

    method = '_validate_agency_assignment'
    previous = instance.__dict__.get(method)
    setattr(instance, method, MethodType(validate, instance))
    try:
        yield
    finally:
        if previous is None:
            delattr(instance, method)
        else:
            setattr(instance, method, previous)


class SuperuserGuardOverride:
    """Scope an instance-only override to a superuser's form validation and save."""
    business_override = None

    def get_form(self, request, obj=None, **kwargs):
        form_class = super().get_form(request, obj, **kwargs)
        if not request.user.is_superuser:
            return form_class
        override = self.business_override

        class SuperuserForm(form_class):
            allow_inactive_agency = True

            def _post_clean(self):
                with override(self.instance):
                    super()._post_clean()

        return SuperuserForm

    def save_model(self, request, obj, form, change):
        if request.user.is_superuser:
            with self.business_override(obj):
                return super().save_model(request, obj, form, change)
        return super().save_model(request, obj, form, change)


class DependentDeletionAdmin:
    """Use Django's protected-object links and separate, explicit confirmations."""
    delete_confirmation_template = 'admin/project_delete_confirmation.html'
    delete_selected_confirmation_template = 'admin/project_delete_selected_confirmation.html'
    delete_confirmation_max_display = None
