import os
import sys
from typing import Dict, List, Tuple

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

CATEGORY_DEFS: Dict[str, List[Tuple[str, str]]] = {
    "Welcome": [
        ("├ようこそ", "text"),
        ("├ルール", "text"),
        ("├招待コード", "text"),
        ("└お知らせ", "text"),
    ],
    "General": [
        ("├雑談", "text"),
        ("├ゲーム", "text"),
        ("└URL", "text"),
        ("その他雑談", "forum"),
        ("VC1", "voice"),
    ],
    "Admin-only": [
        ("├共有事項", "text"),
        ("├入室者確認用チャンネル", "text"),
        ("└botコマンド", "text"),
        ("運営VC", "voice"),
    ],
}


def load_token() -> str:
    load_dotenv()
    token = os.getenv("DISCORD_BOT_TOKEN", "").strip()

    if not token:
        print("DISCORD_BOT_TOKEN が設定されていません。.env.example をコピーして .env を作成してください")
        sys.exit(1)

    return token


async def get_or_create_role(
    guild: discord.Guild, name: str, permissions: discord.Permissions
) -> discord.Role:
    role = discord.utils.get(guild.roles, name=name)
    if role is None:
        role = await guild.create_role(name=name, permissions=permissions, reason="setup")
    else:
        await role.edit(permissions=permissions, reason="setup")
    return role


intents = discord.Intents.default()

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready() -> None:
    try:
        synced = await bot.tree.sync()
        print(f"{len(synced)} 個のコマンドを同期しました")
    except Exception as exc:
        print(f"コマンドの同期に失敗しました: {exc}")

    print(f"{bot.user} としてログインしました")


@bot.tree.command(name="setup", description="カテゴリー、チャンネル、ロールを一括で作成します")
async def setup(interaction: discord.Interaction) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Guild only.", ephemeral=True)
        return

    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Admin only.", ephemeral=True)
        return

    await interaction.response.send_message("setup started.", ephemeral=True)

    guild = interaction.guild

    desired_names = list(CATEGORY_DEFS.keys())
    for channels in CATEGORY_DEFS.values():
        desired_names.extend(name for name, _ in channels)

    existing_map: Dict[str, List[discord.abc.GuildChannel]] = {}
    for ch in guild.channels:
        existing_map.setdefault(ch.name, []).append(ch)

    duplicates = {name: existing_map[name] for name in desired_names if name in existing_map}
    if duplicates:
        print("重複するチャンネル名が見つかりました。セットアップを中止します")
        for name, channels in duplicates.items():
            details = ", ".join(f"{c.id} ({c.type})" for c in channels)
            print(f"- {name}: {details}")

        await interaction.followup.send(
            "重複するチャンネル名が見つかりました。端末を確認してください。セットアップを中止します",
            ephemeral=True,
        )
        return

    try:
        categories: Dict[str, discord.CategoryChannel] = {}
        created_channels: List[discord.abc.GuildChannel] = []
        invite_channel: discord.TextChannel | None = None

        for category_name in CATEGORY_DEFS.keys():
            category = await guild.create_category(category_name, reason="setup")
            categories[category_name] = category

        for category_name, channels in CATEGORY_DEFS.items():
            category = categories[category_name]
            for channel_name, channel_type in channels:
                if channel_type == "text":
                    channel = await guild.create_text_channel(
                        channel_name, category=category, reason="setup"
                    )
                elif channel_type == "voice":
                    channel = await guild.create_voice_channel(
                        channel_name, category=category, reason="setup"
                    )
                elif channel_type == "forum":
                    channel = await guild.create_forum(
                        channel_name, category=category, reason="setup"
                    )
                else:
                    raise ValueError(f"不明なチャンネルタイプ: {channel_type}")

                created_channels.append(channel)

                if channel_name == "├招待コード" and isinstance(
                    channel, discord.TextChannel
                ):
                    invite_channel = channel

        admin_role = await get_or_create_role(
            guild, "Admin", discord.Permissions(administrator=True)
        )
        await interaction.user.add_roles(admin_role, reason="setup")

        member_role = await get_or_create_role(
            guild, "Member", discord.Permissions()
        )
        moderator_role = await get_or_create_role(
            guild,
            "Moderator",
            discord.Permissions(
                kick_members=True,
                ban_members=True,
                moderate_members=True,
                manage_roles=True,
            ),
        )

        bot_member = guild.me
        if bot_member is not None:
            target_position = bot_member.top_role.position - 1
            if target_position > admin_role.position:
                await guild.edit_role_positions(
                    positions={admin_role: target_position}
                )

        everyone_role = guild.default_role
        welcome_overwrites = {
            everyone_role: discord.PermissionOverwrite(
                view_channel=True, send_messages=False
            ),
            member_role: discord.PermissionOverwrite(
                view_channel=True, send_messages=False
            ),
            moderator_role: discord.PermissionOverwrite(
                view_channel=True, send_messages=True
            ),
            admin_role: discord.PermissionOverwrite(
                view_channel=True, send_messages=True
            ),
        }
        general_overwrites = {
            everyone_role: discord.PermissionOverwrite(view_channel=False),
            member_role: discord.PermissionOverwrite(view_channel=True),
            moderator_role: discord.PermissionOverwrite(view_channel=True),
            admin_role: discord.PermissionOverwrite(view_channel=True),
        }
        admin_only_overwrites = {
            everyone_role: discord.PermissionOverwrite(view_channel=False),
            member_role: discord.PermissionOverwrite(view_channel=False),
            moderator_role: discord.PermissionOverwrite(view_channel=True),
            admin_role: discord.PermissionOverwrite(view_channel=True),
        }

        await categories["Welcome"].edit(overwrites=welcome_overwrites)
        await categories["General"].edit(overwrites=general_overwrites)
        await categories["Admin-only"].edit(overwrites=admin_only_overwrites)

        for ch in created_channels:
            await ch.edit(sync_permissions=True)

        if invite_channel is None:
            raise RuntimeError("招待チャンネルが作成されませんでした。")

        invite = await invite_channel.create_invite(
            max_age=0, max_uses=0, unique=True, reason="setup"
        )
        await invite_channel.send(invite.url)

        await interaction.channel.send("セットアップが完了しました。招待URLを送信しました")
        print("セットアップが完了しました")

    except discord.Forbidden:
        print("セットアップを完了するための権限が不足しています")
        await interaction.followup.send(
            "セットアップを完了するための権限が不足しています",
            ephemeral=True,
        )
    except Exception as exc:
        print(f"セットアップに失敗しました: {exc}")
        await interaction.followup.send(
            f"セットアップに失敗しました: {exc.__class__.__name__}",
            ephemeral=True,
        )


if __name__ == "__main__":
    token = load_token()
    bot.run(token)
