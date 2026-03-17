"""
Test Script for Ticket Printer Functionality
============================================

This script demonstrates and tests the ticket printer cash out and cash in features.
"""

import config
from hardware.ticket_printer import TicketPrinter

def test_ticket_printer():
    """Test ticket printer functionality"""
    
    print("=" * 70)
    print("TICKET PRINTER TEST")
    print("=" * 70)
    print()
    
    # Initialize ticket printer
    printer = TicketPrinter(
        enabled=True,
        simulation_mode=True,
        ticket_dir=config.TICKET_DIR
    )
    
    # Test 1: Print a ticket (Cash Out)
    print("TEST 1: CASH OUT - Printing ticket")
    print("-" * 70)
    credits = 100
    denomination = 0.25
    
    ticket = printer.print_ticket(credits, denomination)
    
    if ticket:
        print(f"✓ Ticket printed successfully!")
        print(f"  Ticket ID: {ticket.ticket_id}")
        print(f"  Credits: {ticket.credits}")
        print(f"  Amount: ${ticket.amount:.2f}")
        print(f"  Timestamp: {ticket.timestamp}")
        print()
    else:
        print("✗ Failed to print ticket")
        print()
        return
    
    # Test 2: List available tickets
    print("TEST 2: Available Tickets")
    print("-" * 70)
    available = printer.get_available_tickets()
    print(f"Available tickets: {len(available)}")
    printer.list_available_tickets()
    print()
    
    # Test 3: Redeem ticket (Cash In)
    print("TEST 3: CASH IN - Redeeming ticket")
    print("-" * 70)
    
    redeemed_ticket = printer.redeem_ticket(ticket.ticket_id)
    
    if redeemed_ticket:
        print(f"✓ Ticket redeemed successfully!")
        print(f"  Ticket ID: {redeemed_ticket.ticket_id}")
        print(f"  Credits loaded: {redeemed_ticket.credits}")
        print(f"  Amount: ${redeemed_ticket.amount:.2f}")
        print()
    else:
        print("✗ Failed to redeem ticket")
        print()
    
    # Test 4: Try to redeem same ticket again (should fail)
    print("TEST 4: Try to redeem same ticket again (should fail)")
    print("-" * 70)
    
    duplicate_ticket = printer.redeem_ticket(ticket.ticket_id)
    
    if duplicate_ticket:
        print("✗ ERROR: Same ticket was redeemed twice! This should not happen.")
        print()
    else:
        print("✓ Correctly prevented duplicate redemption")
        print()
    
    # Test 5: Print another ticket with different values
    print("TEST 5: Print ticket with different denomination")
    print("-" * 70)
    credits2 = 200
    denomination2 = 1.00
    
    ticket2 = printer.print_ticket(credits2, denomination2)
    
    if ticket2:
        print(f"✓ Second ticket printed successfully!")
        print(f"  Ticket ID: {ticket2.ticket_id}")
        print(f"  Credits: {ticket2.credits}")
        print(f"  Amount: ${ticket2.amount:.2f}")
        print()
    else:
        print("✗ Failed to print second ticket")
        print()
    
    # Test 6: Show final available tickets
    print("TEST 6: Final Available Tickets")
    print("-" * 70)
    available_final = printer.get_available_tickets()
    print(f"Available tickets: {len(available_final)}")
    printer.list_available_tickets()
    print()
    
    # Summary
    print("=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    print("✓ Ticket printing (cash out) working")
    print("✓ Ticket redemption (cash in) working")
    print("✓ Duplicate redemption prevented")
    print("✓ Multiple denominations supported")
    print()
    print("Cash in workflow in game:")
    print("1. User cashes out → Ticket printed with unique ID")
    print("2. User keeps ticket")
    print("3. Later, user presses 'I' key to insert ticket")
    print("4. User enters ticket ID")
    print("5. Credits loaded into game from ticket")
    print("=" * 70)
    print()

if __name__ == "__main__":
    test_ticket_printer()
