from django import template

register = template.Library()


@register.filter
def deadline_badge(days):
    if days is None:
        return "green"
    elif days <= 7:
        return "red"
    elif days <= 30:
        return "amber"
    else:
        return "green"


@register.inclusion_tag("partials/upcoming_deadlines.html")
def upcoming_deadlines(contracts):
    return {"contracts": contracts}
