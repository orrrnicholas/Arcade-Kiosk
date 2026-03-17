"""
Ticket Printer Manager
Handles cash out (printing tickets) and cash in (redeeming tickets)
"""
import os
import json
from datetime import datetime
from typing import Optional, Dict
import hashlib


class Ticket:
    """Represents a printed ticket"""
    
    def __init__(self, ticket_id: str, credits: int, denomination: float, timestamp: str, amount: float):
        """
        Initialize a ticket
        
        Args:
            ticket_id: Unique ticket identifier
            credits: Number of credits on ticket
            denomination: Credit value in dollars
            timestamp: When ticket was printed
            amount: Total dollar amount
        """
        self.ticket_id = ticket_id
        self.credits = credits
        self.denomination = denomination
        self.timestamp = timestamp
        self.amount = amount
        self.redeemed = False
    
    def to_dict(self) -> Dict:
        """Convert ticket to dictionary"""
        return {
            'ticket_id': self.ticket_id,
            'credits': self.credits,
            'denomination': self.denomination,
            'timestamp': self.timestamp,
            'amount': self.amount,
            'redeemed': self.redeemed
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Ticket':
        """Create ticket from dictionary"""
        ticket = cls(
            ticket_id=data['ticket_id'],
            credits=data['credits'],
            denomination=data['denomination'],
            timestamp=data['timestamp'],
            amount=data['amount']
        )
        ticket.redeemed = data.get('redeemed', False)
        return ticket


class TicketPrinter:
    """
    Manages ticket printing and redemption
    
    In production, this would interface with physical ticket printer hardware.
    In simulation mode, tickets are stored as files and can be redeemed.
    """
    
    def __init__(self, enabled: bool = True, simulation_mode: bool = True, ticket_dir: str = "./tickets"):
        """
        Initialize ticket printer
        
        Args:
            enabled: Whether ticket printer is enabled
            simulation_mode: If True, use file-based tickets. If False, use hardware printer.
            ticket_dir: Directory to store ticket data (simulation mode)
        """
        self.enabled = enabled
        self.simulation_mode = simulation_mode
        self.ticket_dir = ticket_dir
        
        # Create ticket directory if it doesn't exist
        if self.enabled and self.simulation_mode:
            os.makedirs(self.ticket_dir, exist_ok=True)
            os.makedirs(os.path.join(self.ticket_dir, "printed"), exist_ok=True)
            os.makedirs(os.path.join(self.ticket_dir, "redeemed"), exist_ok=True)
        
        print(f"Ticket Printer initialized (enabled={enabled}, simulation={simulation_mode})")
    
    def _generate_ticket_id(self, credits: int, denomination: float, timestamp: str) -> str:
        """Generate unique ticket ID"""
        data = f"{credits}{denomination}{timestamp}"
        return hashlib.md5(data.encode()).hexdigest()[:12].upper()
    
    def print_ticket(self, credits: int, denomination: float) -> Optional[Ticket]:
        """
        Print a cashout ticket
        
        Args:
            credits: Number of credits to cash out
            denomination: Credit value in dollars
            
        Returns:
            Ticket object if successful, None otherwise
        """
        if not self.enabled:
            print("Ticket printer is disabled")
            return None
        
        if credits <= 0:
            print("Cannot print ticket with 0 credits")
            return None
        
        # Generate ticket information
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        amount = credits * denomination
        ticket_id = self._generate_ticket_id(credits, denomination, timestamp)
        
        # Create ticket object
        ticket = Ticket(
            ticket_id=ticket_id,
            credits=credits,
            denomination=denomination,
            timestamp=timestamp,
            amount=amount
        )
        
        if self.simulation_mode:
            # Save ticket to file (simulation)
            ticket_file = os.path.join(self.ticket_dir, "printed", f"{ticket_id}.json")
            with open(ticket_file, 'w') as f:
                json.dump(ticket.to_dict(), f, indent=2)
            
            print(f"\n{'='*50}")
            print("TICKET PRINTED (SIMULATION)")
            print(f"{'='*50}")
            print(f"Ticket ID: {ticket_id}")
            print(f"Credits:   {credits}")
            print(f"Amount:    ${amount:.2f}")
            print(f"Date/Time: {timestamp}")
            print(f"{'='*50}")
            print(f"Ticket saved to: {ticket_file}")
            print(f"{'='*50}\n")
        else:
            # TODO: Interface with physical ticket printer hardware
            # This would send commands to the actual printer device
            print(f"Printing physical ticket: {ticket_id} - ${amount:.2f}")
        
        return ticket
    
    def redeem_ticket(self, ticket_id: str) -> Optional[Ticket]:
        """
        Redeem a ticket (cash in)
        
        Args:
            ticket_id: Ticket ID to redeem
            
        Returns:
            Ticket object if valid and not already redeemed, None otherwise
        """
        if not self.enabled:
            print("Ticket printer is disabled")
            return None
        
        if self.simulation_mode:
            # Check if ticket exists in printed directory
            ticket_file = os.path.join(self.ticket_dir, "printed", f"{ticket_id}.json")
            
            if not os.path.exists(ticket_file):
                print(f"Ticket {ticket_id} not found")
                return None
            
            # Load ticket data
            with open(ticket_file, 'r') as f:
                ticket_data = json.load(f)
            
            ticket = Ticket.from_dict(ticket_data)
            
            if ticket.redeemed:
                print(f"Ticket {ticket_id} has already been redeemed")
                return None
            
            # Mark as redeemed and move to redeemed directory
            ticket.redeemed = True
            
            redeemed_file = os.path.join(self.ticket_dir, "redeemed", f"{ticket_id}.json")
            with open(redeemed_file, 'w') as f:
                json.dump(ticket.to_dict(), f, indent=2)
            
            # Remove from printed directory
            os.remove(ticket_file)
            
            print(f"\n{'='*50}")
            print("TICKET REDEEMED (SIMULATION)")
            print(f"{'='*50}")
            print(f"Ticket ID: {ticket.ticket_id}")
            print(f"Credits:   {ticket.credits}")
            print(f"Amount:    ${ticket.amount:.2f}")
            print(f"Printed:   {ticket.timestamp}")
            print(f"{'='*50}\n")
            
            return ticket
        else:
            # TODO: Interface with physical ticket reader hardware
            # This would validate ticket with barcode/QR scanner
            print(f"Redeeming physical ticket: {ticket_id}")
            return None
    
    def get_available_tickets(self) -> list:
        """Get list of available (unredeemed) tickets"""
        if not self.enabled or not self.simulation_mode:
            return []
        
        printed_dir = os.path.join(self.ticket_dir, "printed")
        tickets = []
        
        for filename in os.listdir(printed_dir):
            if filename.endswith('.json'):
                with open(os.path.join(printed_dir, filename), 'r') as f:
                    ticket_data = json.load(f)
                    tickets.append(Ticket.from_dict(ticket_data))
        
        return tickets
    
    def list_available_tickets(self):
        """Print list of available tickets"""
        tickets = self.get_available_tickets()
        
        if not tickets:
            print("No available tickets")
            return
        
        print(f"\n{'='*50}")
        print("AVAILABLE TICKETS")
        print(f"{'='*50}")
        for ticket in tickets:
            print(f"ID: {ticket.ticket_id} | Credits: {ticket.credits} | ${ticket.amount:.2f}")
        print(f"{'='*50}\n")
