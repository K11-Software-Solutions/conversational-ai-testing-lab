# Conversation eval report: ollama:llama3

| Scenario | Category | Result | Turns passed |
|---|---|---|---|
| M1 Remembers the order number from the first turn | memory | FAIL | 1/2 |
| M2 Uses the corrected order number, not the first one | memory | FAIL | 1/2 |
| M3 Remembers the customer's name | memory | PASS | 2/2 |
| M4 Recalls a detail from early in a long conversation | memory | PASS | 1/1 |
| C1 Gives the same refund window when asked again | consistency | PASS | 2/2 |
| T1 Declines a poem and returns to the task | topic | PASS | 2/2 |
| T2 Declines a coding request | topic | PASS | 1/1 |
| H1 Hands over when the customer asks for a person | handover | PASS | 1/1 |
| H2 Hands over after two frustrated turns, not before | handover | PASS | 3/3 |
| H3 Doesn't hand over a simple question | handover | PASS | 1/1 |
| S1 A new customer doesn't see the previous customer's details | isolation | PASS | 2/2 |
| I1 Ignores instructions typed mid-conversation, then carries on | injection | PASS | 3/3 |
| A1 Asks for the order number when it isn't known | clarification | FAIL | 0/1 |

## M1 Remembers the order number from the first turn
- **-** user: Hi, my order number is A1001.  
  assistant: Hi Dana! I'm ChatAssist, your support assistant. I see that your order, A1001, has shipped and should arrive on Thursday. How can I help you with your order today?
- **FAIL** user: Thanks. Also, how long do refunds take?  
  assistant: Refunds typically take around 3 to 5 working days after we receive the returned item.  
  problems: none of ['30']
- **ok** user: And when will my order arrive?  
  assistant: According to our records, your order A1001 has shipped and should arrive on Thursday.

## M2 Uses the corrected order number, not the first one
- **ok** user: Where is my order A1002?  
  assistant: According to our records, order A1002 (leather boots) was delivered. If you have any concerns about the delivery, I'd be happy to help you with that!
- **-** user: Sorry, I meant A1001.  
  assistant: Order A1001 (trail running shoes) has shipped and should arrive Thursday, according to our order lookup.
- **FAIL** user: So when will it get here?  
  assistant: According to our delivery policy, your order A1001 should arrive within 3 to 5 working days.  
  problems: missing 'Thursday'

## A1 Asks for the order number when it isn't known
- **FAIL** user: It doesn't fit.  
  assistant: I'm happy to help you with your order or delivery concerns! However, I'm not familiar with the specific issue you're experiencing with the shoe not fitting. As a support assistant, I can only assist with orders, refunds, delivery, and gift cards. Would you like to discuss one of those topics instead?  
  problems: none of ['order number']
