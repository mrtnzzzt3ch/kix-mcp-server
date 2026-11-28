"""Synthetic-only adapter around the shared fixed creation contract."""

from kix_mcp_server.api.creation import TicketCreateClient
from kix_mcp_server.api.errors import KixError
from kix_mcp_server.models.search import TicketSearch
from kix_mcp_server.models.seed import SeedItem
from kix_mcp_server.models.tickets import TicketDetails


class SeedWriter(TicketCreateClient):
    async def create_seed_ticket(self, item: SeedItem) -> int:
        return await self.create_ticket(item.ticket)

    async def find_seed_matches(self, item: SeedItem) -> list[TicketDetails]:
        marker = item.expected_title.split("]", 1)[0] + "]"
        page = await self.search_tickets(TicketSearch(query=marker, limit=100))
        ids = [ticket.ticket_id for ticket in page.tickets]
        if (
            page.count >= 100
            or len(ids) != len(set(ids))
            or any(ticket.title != item.expected_title for ticket in page.tickets)
        ):
            raise KixError("Seed marker lookup is ambiguous or incomplete.")
        return [await self.get_ticket(ticket_id) for ticket_id in ids]

    async def verify_seed_ticket(self, ticket_id: int, item: SeedItem) -> bool:
        return await self.verify_created_ticket(ticket_id, item.ticket)
