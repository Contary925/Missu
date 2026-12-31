from functions.call_function import call_function
from functions.cutword import cutword
from functions.react import check_for_reactions
from functions.reply import check_for_replies
from functions.full_command_alias import check_for_alias
from functions.emojis.webhooks import check_for_emojis

prefix1 = 'uwu'
prefix2 = 'уву'
async def on_msg(client, message):
    if message.author == client.user:
        return
    await check_for_reactions(message) 
    await check_for_replies(message)
    if message.author.bot:
        return
    content = await check_for_alias(message.author.id, message.content)
    called = False
    if content.lower().startswith(prefix1):
        content = cutword(content, prefix1)
        called = True
    if content.lower().startswith(prefix2):
        content = cutword(content, prefix2)
        called = True
    if called:
        #print(f"Message:\n{content}\nSent by user:\n{message.author.name}, ID {message.author.id}")
        return await call_function(client, message, content)
    await check_for_emojis(message)
    return