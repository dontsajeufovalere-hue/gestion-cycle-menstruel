from django_filters import rest_framework as filters


class FiltreIntervalleDates(filters.FilterSet):
    """?dateMin=2026-12-01&dateMax=2026-12-31 (bornes incluses) sur `date_observation`.

    Les sous-classes ajoutent le filtre de l'élément (?symptome=, ?humeur=, ?manifestation=)
    et déclarent `Meta.model`.
    """

    date_min = filters.DateFilter(field_name="date_observation", lookup_expr="gte")
    date_max = filters.DateFilter(field_name="date_observation", lookup_expr="lte")
