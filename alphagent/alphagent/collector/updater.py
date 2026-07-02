from typing import Any, Dict

LIST_FIELDS = {"activities", "gateways", "connections", "start_events", "end_events"}


class DataUpdater:
    def update(
        self,
        collected_data: Dict[str, Any],
        field_path: str,
        value: Any,
        source: str = "user",
    ) -> Dict[str, Any]:
        del source
        path_parts = field_path.split(".")

        if len(path_parts) == 1:
            collected_data[path_parts[0]] = value
        elif len(path_parts) == 2:
            section, field = path_parts
            if section not in collected_data:
                collected_data[section] = {}

            if field in LIST_FIELDS:
                if field not in collected_data[section]:
                    collected_data[section][field] = []

                if isinstance(value, list):
                    collected_data[section][field].extend(value)
                elif isinstance(value, dict):
                    item_id = (
                        value.get("activity_id")
                        or value.get("gateway_id")
                        or value.get("event_id")
                        or value.get("event_type")
                    )

                    if item_id:
                        for index, existing in enumerate(collected_data[section][field]):
                            existing_id = (
                                existing.get("activity_id")
                                or existing.get("gateway_id")
                                or existing.get("event_id")
                                or existing.get("event_type")
                            )
                            if existing_id == item_id:
                                collected_data[section][field][index] = value
                                return collected_data

                    collected_data[section][field].append(value)
                else:
                    collected_data[section][field] = value
            else:
                collected_data[section][field] = value
        elif len(path_parts) == 3:
            section, field, subfield = path_parts
            if section not in collected_data:
                collected_data[section] = {}
            if field not in collected_data[section]:
                collected_data[section][field] = [] if isinstance(value, list) else {}
            if isinstance(collected_data[section][field], list):
                item_id = None
                if isinstance(value, dict):
                    item_id = (
                        value.get("activity_id")
                        or value.get("gateway_id")
                        or value.get("event_id")
                    )

                if item_id:
                    for index, existing in enumerate(collected_data[section][field]):
                        existing_id = (
                            existing.get("activity_id")
                            or existing.get("gateway_id")
                            or existing.get("event_id")
                        )
                        if existing_id == item_id:
                            collected_data[section][field][index] = value
                            return collected_data

                collected_data[section][field].append(value)
            else:
                collected_data[section][field][subfield] = value

        return collected_data

    def update_delta(
        self,
        collected_data: Dict[str, Any],
        field_path: str,
        delta: Any,
        source: str = "user",
    ) -> Dict[str, Any]:
        del source
        if not isinstance(delta, dict):
            return self.update(collected_data, field_path, delta)

        path_parts = field_path.split(".")
        target = collected_data

        for part in path_parts[:-1]:
            target = target.setdefault(part, {})

        leaf = path_parts[-1]
        if leaf not in target or not isinstance(target[leaf], dict):
            target[leaf] = {}

        target[leaf].update(delta)
        return collected_data
