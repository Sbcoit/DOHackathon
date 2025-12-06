from openai import OpenAI
from backend.config import settings
from backend.models.schemas import AgentAction
from typing import List, Dict, Optional
import json
import httpx


class GradientAgent:
    """Gradient AI agent for reasoning and decision-making"""
    
    def __init__(self):
        if not settings.gradient_agent_endpoint:
            raise ValueError(
                "GRADIENT_AGENT_ENDPOINT is not configured. "
                "Please set it in your .env file: GRADIENT_AGENT_ENDPOINT=https://<your-agent-name>.agents.do-ai.run"
            )
        if not settings.gradient_agent_access_key:
            raise ValueError(
                "GRADIENT_AGENT_ACCESS_KEY is not configured. "
                "Please set it in your .env file."
            )
        
        # Check if endpoint contains placeholder (case-insensitive check)
        endpoint_lower = settings.gradient_agent_endpoint.lower()
        if '<your-agent-name>' in endpoint_lower or '%3cyour-agent-name%3e' in endpoint_lower or 'your-agent-name' in endpoint_lower:
            raise ValueError(
                f"GRADIENT_AGENT_ENDPOINT contains placeholder. "
                f"Current value: {settings.gradient_agent_endpoint[:50]}... "
                f"Please replace '<your-agent-name>' with your actual Gradient AI agent name in the .env file."
            )
        
        # Ensure endpoint doesn't already have /api/v1/ suffix
        # Gradient AI agents use OpenAI-compatible API at /api/v1/chat/completions
        endpoint = settings.gradient_agent_endpoint.rstrip('/')
        if not endpoint.endswith('/api/v1'):
            endpoint = f"{endpoint}/api/v1"
        
        print(f"[GradientAgent] Initialized with endpoint: {endpoint}")
        
        # Create OpenAI client with Gradient AI endpoint
        # Gradient AI agents are OpenAI-compatible, so we can use the OpenAI client
        # Use httpx with longer timeout for Gradient AI agents
        http_client = httpx.Client(
            timeout=httpx.Timeout(120.0, connect=10.0),  # 120s total, 10s connect
            verify=True
        )
        self.client = OpenAI(
            base_url=f"{endpoint}/",
            api_key=settings.gradient_agent_access_key,
            http_client=http_client
        )
    
    def get_action(
        self,
        listings: List[Dict],
        conversation_history: Dict[str, List[Dict]],
        negotiation_round: int,
        max_rounds: int = 5
    ) -> AgentAction:
        """
        Get next action from Gradient AI agent based on context.
        
        Args:
            listings: List of listings being negotiated
            conversation_history: Dict mapping listing_id to conversation messages
            negotiation_round: Current round number
            max_rounds: Maximum number of negotiation rounds
        
        Returns:
            AgentAction with structured JSON output
        """
        
        # Format context for the agent
        context = self._format_context(listings, conversation_history, negotiation_round, max_rounds)
        
        prompt = f"""You are a negotiation agent helping a user buy items. Your job is to analyze listings, negotiate with sellers, and select the best deal.

{context}

Based on this information, decide what action(s) to take next. You can respond with EITHER:

1. A single action (for one seller):
{{
    "action": "sendOffer|counterOffer|accept|reject|selectBestDeal",
    "seller_id": "seller_id_if_applicable",
    "listing_id": "listing_id_if_applicable",
    "offer_price": number_if_applicable,
    "reasoning": "your detailed reasoning for this action"
}}

2. Multiple actions (for parallel negotiation with all sellers):
{{
    "actions": [
        {{
            "action": "sendOffer|counterOffer|accept|reject",
            "seller_id": "seller_id_1",
            "listing_id": "listing_id_1",
            "offer_price": number,
            "reasoning": "reasoning for seller 1"
        }},
        {{
            "action": "sendOffer|counterOffer|accept|reject",
            "seller_id": "seller_id_2",
            "listing_id": "listing_id_2",
            "offer_price": number,
            "reasoning": "reasoning for seller 2"
        }}
    ]
}}

Action rules:
- "sendOffer": Send an initial offer to a listing (use 10-15% below asking price)
- "counterOffer": Respond to a seller's counter-offer
- "accept": Accept a seller's offer/counter-offer
- "reject": Reject a listing and stop negotiating
- "selectBestDeal": Choose the best deal from all listings and conclude negotiation

CRITICAL GUIDELINES:
- In round 1, you MUST send offers to ALL sellers simultaneously using the "actions" array format
- After round 1, continue negotiating with all active sellers in parallel
- CRITICAL: You can ONLY send ONE action per listing per round. Do NOT send multiple counter-offers for the same listing in one round.
- Wait for seller responses before sending the next counter-offer - you will see their response in the next round's conversation history
- Negotiate strategically - don't accept too quickly, but don't be too aggressive
- Each conversation MUST reach a conclusive end - either:
  a) Both parties agree on a price (seller accepts your offer OR you accept seller's counter-offer)
  b) You explicitly reject the listing after multiple rounds
  c) Maximum rounds reached
- IMPORTANT: Do NOT accept a deal in round 1 or 2 unless the seller explicitly accepts your offer first
- If a seller accepts your offer, you MUST respond with an "accept" action to confirm the deal
- In rounds 3-{max_rounds}: If a seller makes a reasonable counter-offer (within 10% of your last offer OR within 5% of the original listing price), you SHOULD accept it
- In round {max_rounds}: You MUST accept the best counter-offer available for each active listing. Do NOT use "selectBestDeal" - instead, accept the best offer from each seller, then the system will automatically select the lowest price.
- If negotiation reaches round {max_rounds}, you MUST either accept the best offer OR return "selectBestDeal" action to conclude
- CRITICAL: After {max_rounds} rounds, you MUST conclude by either accepting a deal or using "selectBestDeal"
- Only use "selectBestDeal" when ALL conversations have reached a conclusion (accepted, rejected, or max rounds) OR when round {max_rounds} is reached
- Consider total cost (price + shipping) when comparing deals
- Provide clear reasoning for each decision
- Ensure each conversation has at least 3-4 messages before concluding (unless seller explicitly accepts early)

Respond with ONLY the JSON, no additional text."""

        print(f"[GradientAgent] Calling agent with prompt length: {len(prompt)}")
        print(f"[GradientAgent] Endpoint: {self.client.base_url}")

        try:
            # For Gradient AI agents, the model parameter might need to be empty or the agent name
            # Try without model first, or use empty string
            print(f"[GradientAgent] Making API call to: {self.client.base_url}chat/completions")
            print(f"[GradientAgent] Prompt preview: {prompt[:200]}...")
            
            response = self.client.chat.completions.create(
                model="",  # Try empty string instead of "n/a"
                messages=[
                    {
                        "role": "system",
                        "content": "You are a negotiation agent that outputs structured JSON actions. Always respond with valid JSON only."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
            )
            
            if not response.choices or not response.choices[0].message:
                raise ValueError("Empty response from Gradient agent")
            
            response_text = response.choices[0].message.content.strip()
            print(f"[GradientAgent] Received response: {response_text[:200]}...")
        except Exception as e:
            print(f"[GradientAgent] Error calling agent: {str(e)}")
            print(f"[GradientAgent] Error type: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            raise
            
            # Clean up response text
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
        # Extract JSON from response (handle cases where there's extra text after JSON)
        # Try to find the first complete JSON object
        json_start = response_text.find('{')
        if json_start == -1:
            raise ValueError("No JSON object found in response")
        
        # Find the matching closing brace
        brace_count = 0
        json_end = -1
        for i in range(json_start, len(response_text)):
            if response_text[i] == '{':
                brace_count += 1
            elif response_text[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    json_end = i + 1
                    break
        
        if json_end == -1:
            # If we can't find matching braces, try parsing the whole thing
            # and catch the error to extract just the JSON part
            try:
                action_data = json.loads(response_text)
            except json.JSONDecodeError as e:
                # Extract just the JSON portion up to the error position
                json_text = response_text[:e.pos] if hasattr(e, 'pos') else response_text
                # Try to find the last complete JSON object
                last_brace = json_text.rfind('}')
                if last_brace != -1:
                    json_text = json_text[:last_brace + 1]
                action_data = json.loads(json_text)
        else:
            # Extract just the JSON portion
            json_text = response_text[json_start:json_end]
            action_data = json.loads(json_text)
        
        # Handle different response formats from the agent
        # Case 1: Agent returns multiple actions in an array
        if "actions" in action_data and isinstance(action_data.get("actions"), list):
            actions_list = action_data["actions"]
            if len(actions_list) == 0:
                raise ValueError("Agent returned empty actions array")
            # Return the list of actions to process in parallel
            print(f"[GradientAgent] Agent returned {len(actions_list)} actions, will process in parallel")
            return [AgentAction(**action) for action in actions_list]
        
        # Case 2: Agent returns a single action object (expected format)
        # Ensure required fields are present
        if "action" not in action_data:
            raise ValueError(f"Missing 'action' field in agent response. Got: {list(action_data.keys())}")
        
        # Ensure reasoning is present (required field)
        if "reasoning" not in action_data or not action_data["reasoning"]:
            action_data["reasoning"] = action_data.get("reasoning", "No reasoning provided")
        
        print(f"[GradientAgent] Creating AgentAction with: action={action_data.get('action')}, listing_id={action_data.get('listing_id')}, seller_id={action_data.get('seller_id')}")
        
        return AgentAction(**action_data)
    
    def select_best_deal(
        self,
        listings: List[Dict],
        conversation_history: Dict[str, List[Dict]]
    ) -> Dict:
        """
        Select the best deal from all listings.
        
        Returns:
            Dict with listing_id, price, and reasoning
        """
        
        context = self._format_context(listings, conversation_history, 0, 0)
        
        prompt = f"""You are analyzing completed negotiations to select the best deal for the user.

{context}

Review ALL conversations above. For each listing, identify:
1. The final agreed-upon price (or best counter-offer if no acceptance)
2. Total cost including shipping
3. Whether the seller accepted any offer
4. Seller's negotiation style and responsiveness

CRITICAL: When writing your reasoning, ALWAYS use the ACTUAL SELLER NAMES (e.g., "Sarah Chen", "Marcus Rodriguez", "James Thompson") from the listings above. NEVER use generic names like "Bargain Hunter", "Flexible Seller", or "TechDeals Pro". Use the seller_name field from each listing.

Based on all negotiations, select the SINGLE best deal considering:
- Final price (including shipping) - LOWER IS BETTER
- Whether a deal was accepted (accepted deals are preferred)
- Seller responsiveness and willingness to negotiate
- Item condition
- Overall value proposition

IMPORTANT: 
- If a deal was ACCEPTED, that's usually the best choice
- Compare total costs (price + shipping) across all listings
- Choose the listing with the best overall value
- ALWAYS refer to sellers by their actual names (seller_name), not by personality or seller_id

Respond with ONLY valid JSON:
{{
    "listing_id": "best_listing_id",
    "price": final_price,
    "reasoning": "detailed explanation comparing all options and why this specific listing is the best deal. ALWAYS use actual seller names (e.g., Sarah Chen, Marcus Rodriguez, James Thompson) from the listings. Reference specific prices, shipping costs, and acceptance status. Example: 'Sarah Chen offers the best price at $996.55' NOT 'Bargain Hunter offers the best price'."
}}

Respond with ONLY the JSON, no additional text."""

        print(f"[GradientAgent] Calling select_best_deal with prompt length: {len(prompt)}")

        try:
            print(f"[GradientAgent] Making select_best_deal API call")
            response = self.client.chat.completions.create(
                model="",  # Try empty string instead of "n/a"
                messages=[
                    {
                        "role": "system",
                        "content": "You are a deal selection agent. Always respond with valid JSON only."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.5,
            )
            
            if not response.choices or not response.choices[0].message:
                raise ValueError("Empty response from Gradient agent")
            
            response_text = response.choices[0].message.content.strip()
            print(f"[GradientAgent] Received select_best_deal response: {response_text[:200]}...")
            
            # Clean up response
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
        except Exception as e:
            print(f"[GradientAgent] Error in select_best_deal: {str(e)}")
            import traceback
            traceback.print_exc()
            raise
        
        # Extract JSON from response (handle cases where there's extra text after JSON)
        # Try to find the first complete JSON object
        json_start = response_text.find('{')
        if json_start == -1:
            raise ValueError("No JSON object found in response")
        
        # Find the matching closing brace
        brace_count = 0
        json_end = -1
        for i in range(json_start, len(response_text)):
            if response_text[i] == '{':
                brace_count += 1
            elif response_text[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    json_end = i + 1
                    break
        
        if json_end == -1:
            # If we can't find matching braces, try parsing the whole thing
            # and catch the error to extract just the JSON part
            try:
                return json.loads(response_text)
            except json.JSONDecodeError as e:
                # Extract just the JSON portion up to the error position
                json_text = response_text[:e.pos] if hasattr(e, 'pos') else response_text
                # Try to find the last complete JSON object
                last_brace = json_text.rfind('}')
                if last_brace != -1:
                    json_text = json_text[:last_brace + 1]
                return json.loads(json_text)
        else:
            # Extract just the JSON portion
            json_text = response_text[json_start:json_end]
            return json.loads(json_text)
    
    def _format_context(
        self,
        listings: List[Dict],
        conversation_history: Dict[str, List[Dict]],
        negotiation_round: int,
        max_rounds: int
    ) -> str:
        """Format context for the agent"""
        
        context_parts = [
            f"Negotiation Round: {negotiation_round}/{max_rounds}\n",
            "\n=== AVAILABLE LISTINGS ===\n"
        ]
        
        for listing in listings:
            listing_id = listing.get("id", "")
            total_cost = listing.get("initial_price", 0) + (0 if listing.get("free_shipping") else listing.get("shipping_cost", 0))
            
            context_parts.append(
                f"Listing ID: {listing_id}\n"
                f"- Item: {listing.get('item_name', '')}\n"
                f"- Seller: {listing.get('seller_name', '')} ({listing.get('seller_id', '')})\n"
                f"- Seller Personality: {listing.get('seller_personality', '')}\n"
                f"- Initial Price: ${listing.get('initial_price', 0):.2f}\n"
                f"- Shipping: ${listing.get('shipping_cost', 0):.2f} ({'FREE' if listing.get('free_shipping') else 'paid'})\n"
                f"- Total Cost: ${total_cost:.2f}\n"
                f"- Condition: {listing.get('condition', '')}\n"
            )
            
            # Add conversation history for this listing
            if listing_id in conversation_history and conversation_history[listing_id]:
                context_parts.append(f"\nConversation with {listing.get('seller_name', '')}:\n")
                for msg in conversation_history[listing_id]:
                    sender = msg.get("sender", "unknown")
                    content = msg.get("content", "")
                    offer = msg.get("offer_price")
                    accepted = msg.get("accepted")
                    
                    msg_text = f"  {sender}: {content}"
                    if offer:
                        msg_text += f" (Offer: ${offer:.2f})"
                    if accepted is not None:
                        msg_text += f" [Accepted: {accepted}]"
                    context_parts.append(msg_text + "\n")
                context_parts.append("\n")
            else:
                context_parts.append("(No conversation yet)\n\n")
        
        return "".join(context_parts)
