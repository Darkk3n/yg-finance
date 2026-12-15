"""Admin commands (DATA_MODEL §4: households and invites are created here, never by an endpoint).

Usage, from the repo root:
    pnpm cli create-household "Casa"
    pnpm cli create-invite person@example.com [--household-id ID] [--days 7]
    pnpm cli list-households
    pnpm cli dev-user person@example.com "Name" [--household-id ID]   (only with DEV_LOGIN=true)
"""

import argparse
import asyncio
import sys
import uuid

from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import SessionLocal, engine
from app.services import dev, invites


async def cmd_create_household(args: argparse.Namespace) -> int:
    async with SessionLocal() as session:
        household = await invites.create_household(session, args.name)
        await session.commit()
    print(f"Household created: {household.name}  (id {household.id})")
    return 0


async def cmd_list_households(_args: argparse.Namespace) -> int:
    async with SessionLocal() as session:
        households = await invites.list_households(session)
    if not households:
        print("No households yet. Create one with: pnpm cli create-household NAME")
    for household in households:
        print(f"{household.id}  {household.name}")
    return 0


async def pick_household(session: AsyncSession, household_id: uuid.UUID | None) -> uuid.UUID | None:
    """The given id, or the only household there is. None (after printing why) otherwise."""
    if household_id is not None:
        return household_id
    # With a single household (the normal case) there is nothing to choose.
    households = await invites.list_households(session)
    if len(households) != 1:
        print(
            f"There are {len(households)} households; pass --household-id "
            "(see `pnpm cli list-households`).",
            file=sys.stderr,
        )
        return None
    return households[0].id


async def cmd_create_invite(args: argparse.Namespace) -> int:
    async with SessionLocal() as session:
        household_id = await pick_household(session, args.household_id)
        if household_id is None:
            return 1

        try:
            created = await invites.create_invite(session, household_id, args.email, args.days)
        except ValidationError:
            print(f"Not a valid email address: {args.email}", file=sys.stderr)
            return 1
        await session.commit()

    expires = f"{created.invite.expires_at:%Y-%m-%d %H:%M} UTC"
    print(f"Invite for {created.invite.email}, valid until {expires}")
    print("Send this link (it is shown only now):")
    print(created.link)
    return 0


async def cmd_dev_user(args: argparse.Namespace) -> int:
    if not get_settings().dev_login:
        print("dev-user needs DEV_LOGIN=true in the local .env.", file=sys.stderr)
        return 1
    async with SessionLocal() as session:
        household_id = await pick_household(session, args.household_id)
        if household_id is None:
            return 1
        try:
            user = await dev.create_user(session, household_id, args.email, args.name)
            await session.commit()
        except ValidationError:
            print(f"Not a valid email address: {args.email}", file=sys.stderr)
            return 1
        except IntegrityError:
            print(f"There is already a user with the email {args.email}.", file=sys.stderr)
            return 1
    print(f"User created: {user.display_name} <{user.email}>  (id {user.id})")
    print("Sign in with “Entrar sin llave de acceso” on the login screen (pnpm dev).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pnpm cli", description="Finanzas YG admin commands.")
    commands = parser.add_subparsers(dest="command", required=True)

    household = commands.add_parser("create-household", help="Create a household.")
    household.add_argument("name")
    household.set_defaults(handler=cmd_create_household)

    listing = commands.add_parser("list-households", help="List households and their ids.")
    listing.set_defaults(handler=cmd_list_households)

    invite = commands.add_parser("create-invite", help="Create a single-use invite link.")
    invite.add_argument("email")
    invite.add_argument("--household-id", type=uuid.UUID, default=None)
    invite.add_argument("--days", type=int, default=invites.DEFAULT_INVITE_DAYS)
    invite.set_defaults(handler=cmd_create_invite)

    dev_user = commands.add_parser(
        "dev-user", help="Local development: create a user without invite or passkey."
    )
    dev_user.add_argument("email")
    dev_user.add_argument("name")
    dev_user.add_argument("--household-id", type=uuid.UUID, default=None)
    dev_user.set_defaults(handler=cmd_dev_user)

    return parser


async def run(args: argparse.Namespace) -> int:
    try:
        return await args.handler(args)
    finally:
        await engine.dispose()


def main() -> None:
    args = build_parser().parse_args()
    sys.exit(asyncio.run(run(args)))


if __name__ == "__main__":
    main()
