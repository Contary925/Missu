
import random
import re

from classes.user import User


def _parse_items(items_string: str) -> list[str]:
    return [
        item.strip()
        for item in items_string.split(',')
        if item.strip()
    ]


def _find_list_name(user_gamble_lists: dict, args: str):
    for list_name in sorted(
        user_gamble_lists,
        key=len,
        reverse=True,
    ):
        if args.startswith(list_name):
            return list_name

    return None


async def choose(client, message, content):
    command, args = (content + ' ').split(' ', maxsplit=1)
    command = command.strip()
    args = args.strip()

    match command:
        case 'create':
            return await create_items_list(client, message, args)
        case 'add':
            return await add_items_to_list(client, message, args)
        case 'remove':
            return await remove_items_from_list(client, message, args)
        case 'show':
            return await show_gamble_lists(client, message, args)

    return await choose_random_item(client, message, content)


async def choose_random_item(client, message, content):
    if content.strip() == '':
        return await message.channel.send('Nothing to choose from!')

    user = User(message.author.id)
    user_gamble_lists = user.gamble_lists

    mutations = None

    list_name = _find_list_name(user_gamble_lists, content)

    if list_name is not None:
        mutations = content[len(list_name):]
        items = user_gamble_lists[list_name]

        if not items:
            return await message.channel.send('The list is empty!')

        mutations = re.findall(
            r'([+-])\s*(.*?)(?=\s+[+-]|$)',
            mutations,
        )

        added = []
        removed = []

        for sign, mutation in mutations:
            if sign == '+':
                added.append(mutation.strip())
            else:
                removed.append(mutation.strip())

        items = list(dict.fromkeys(items + added))

        for item_to_remove in removed:
            try:
                items.remove(item_to_remove)
            except ValueError:
                continue

    else:
        items = content.split(',')

    weights = [-1 for _ in items]
    set_weight_counter = 0
    weight_left = 100.0

    for i in range(len(items)):
        if items[i].endswith('%'):
            try:
                weight = float(
                    items[i].rsplit(' ', maxsplit=1)[1]
                    .replace('%', '')
                )

                if not 0 <= weight <= 100:
                    return await message.channel.send(
                        'Invalid percentage value!'
                    )

                weights[i] = weight
                items[i] = items[i].rsplit(' ', maxsplit=1)[0]
                set_weight_counter += 1
                weight_left -= weight

            except (ValueError, IndexError):
                return await message.channel.send(
                    'Found a percent symbol but could not retrieve percentage...'
                )

    if weight_left < 0:
        return await message.channel.send(
            'The sum of percentages set exceeds 100%!'
        )

    unset_counter = len(weights) - set_weight_counter

    if unset_counter == 0 and weight_left > 0:
        return await message.channel.send(
            'All items have explicit weights, but their sum is less than 100%!'
        )

    if unset_counter > 0:
        for i in range(len(weights)):
            if weights[i] == -1:
                weights[i] = weight_left / unset_counter

    try:
        result = random.choices(
            items,
            weights=weights,
            k=1,
        )[0]
    except (ValueError, IndexError, ZeroDivisionError):
        return await message.channel.send(
            'Could not choose an item. Check the list and its weights!'
        )

    return await message.channel.send(
        f'The winner is: **{result.strip()}**!'
    )


async def create_items_list(client, message, args):
    user = User(message.author.id)

    if '=' not in args:
        args += '='

    list_name, items_string = args.split('=', maxsplit=1)

    list_name = list_name.strip()
    items = _parse_items(items_string.strip())

    if not list_name:
        return await message.channel.send(
            'List name cannot be empty!'
        )

    def create(lists):
        lists[list_name] = items

    user._mutate_data(
        'gamble_lists',
        create,
        default={},
    )

    return await message.channel.send(
        f'Done! Created a list **{list_name}** containing **{len(items)}** items!'
    )


async def add_items_to_list(client, message, args):
    user = User(message.author.id)
    items = _parse_items(args)

    def add(lists):
        list_name = _find_list_name(lists, args)

        if list_name is None:
            return None

        if not isinstance(lists[list_name], list):
            raise TypeError(
                f'Invalid gamble list: {list_name}'
            )

        items_string = args[len(list_name):].strip()
        items_to_add = _parse_items(items_string)

        lists[list_name] = list(
            dict.fromkeys(lists[list_name] + items_to_add)
        )

        return list_name, len(items_to_add)

    result = user._mutate_data(
        'gamble_lists',
        add,
        default={},
    )

    if result is None:
        return await message.channel.send('Unknown list!')

    list_name, added_count = result

    return await message.channel.send(
        f'Done! Added **{added_count}** items to list **{list_name}**!'
    )


async def remove_items_from_list(client, message, args):
    user = User(message.author.id)
    items_to_remove = _parse_items(args)

    def remove(lists):
        list_name = _find_list_name(lists, args)

        if list_name is None:
            return None

        if not isinstance(lists[list_name], list):
            raise TypeError(
                f'Invalid gamble list: {list_name}'
            )

        items_string = args[len(list_name):].strip()
        requested_items = _parse_items(items_string)

        current_items = lists[list_name]
        removed_count = 0

        for item in requested_items:
            try:
                current_items.remove(item)
                removed_count += 1
            except ValueError:
                continue

        return list_name, removed_count

    result = user._mutate_data(
        'gamble_lists',
        remove,
        default={},
    )

    if result is None:
        return await message.channel.send('Unknown list!')

    list_name, removed_count = result

    return await message.channel.send(
        f'Done! Removed **{removed_count}** items from list **{list_name}**!'
    )


async def show_gamble_lists(client, message, args):
    user = User(message.author.id)
    user_gamble_lists = user.gamble_lists

    text = 'Your gamble lists:\n'

    for list_name, items in user_gamble_lists.items():
        text += f'## {list_name}:\n'

        if items:
            text += '```' + ', '.join(items) + '```\n'
        else:
            text += 'Empty!\n'

    if not user_gamble_lists:
        text = "You don't have any gamble lists setup!"

    return await message.channel.send(text)
