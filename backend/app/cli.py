"""Admin commands (DATA_MODEL §4: households and invites are created here, never by an endpoint).

Usage, from the repo root:
    pnpm cli create-household "Casa"
    pnpm cli create-invite person@example.com [--household-id ID] [--days 7]
    pnpm cli list-households
"""

import argparse
import asyncio
import sys
import uuid

from pydantic import ValidationError

from app.db import SessionLocal, engine
from app.services import invites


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


async def cmd_create_invite(args: argparse.Namespace) -> int:
    async with SessionLocal() as session:
        if args.household_id is not None:
            household_id = args.household_id
        else:
            # With a single household (the normal case) there is nothing to choose.
            households = await invites.list_households(session)
            if len(households) != 1:
                print(
                    f"There are {len(households)} households; pass --household-id "
                    "(see `pnpm cli list-households`).",
                    file=sys.stderr,
                )
                return 1
            household_id = households[0].id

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
