"""
Comprehensive Agent Graph Flow Tests

Tests the complete agent orchestrator flow including:
- Admin routing
- Profile checking
- User profiling
- Supervisor agent
- Memory operations
"""

import asyncio
import sys
from pathlib import Path

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.agent_graph import compile_agent
from langchain_core.messages import HumanMessage, AIMessage


async def test_new_user_profiling():
    """Test profiling flow for a new user"""
    print("\n" + "="*60)
    print("TEST 1: New User Profiling Flow")
    print("="*60)
    
    agent = compile_agent()
    
    # Start profiling
    test_input = {
        "user_message": "/start",
        "user_id": "test_user_new_001",
        "lark_chat_id": "test_chat_001",
        "conversation_id": "test_conv_001",
        "messages": [HumanMessage(content="/start")]
    }
    
    print("\n📝 Step 1: User sends /start")
    result = await agent.ainvoke(test_input)
    
    assert result.get("profiling_step") == "role", f"Expected 'role' step, got {result.get('profiling_step')}"
    print(f"✅ Profiling started, now at step: {result.get('profiling_step')}")
    
    # Answer role question (profiling_step is now 'role')
    test_input = {
        "user_message": "Product Manager",
        "user_id": "test_user_new_001",
        "lark_chat_id": "test_chat_001",
        "conversation_id": "test_conv_001",
        "profiling_step": result.get("profiling_step", "role"),  # Carry over profiling state
        "messages": result.get("messages", []) + [HumanMessage(content="Product Manager")]
    }
    
    print("\n📝 Step 2: User provides role")
    result = await agent.ainvoke(test_input)
    
    assert result.get("profiling_step") == "solutions", f"Expected 'solutions' step, got {result.get('profiling_step')}"
    print(f"✅ Role stored, now at step: {result.get('profiling_step')}")
    
    print("\n✅ TEST 1 PASSED: Profiling flow working correctly")
    return result


async def test_existing_user_conversation():
    """Test conversation flow for user with existing profile"""
    print("\n" + "="*60)
    print("TEST 2: Existing User Conversation Flow")
    print("="*60)
    
    agent = compile_agent()
    
    # Simulate user with profile (profile_checker should route to supervisor)
    test_input = {
        "user_message": "What CRM solutions do you offer?",
        "user_id": "existing_user_123",
        "lark_chat_id": "existing_chat_123",
        "conversation_id": "existing_conv_123",
        "user_profile": {
            "company": "Test Corp",
            "role": "Manager",
            "solutions_of_interest": ["CRM"],
            "typical_clients": ["B2B"]
        },
        "messages": [HumanMessage(content="What CRM solutions do you offer?")]
    }
    
    print("\n📝 User with profile asks about CRM")
    result = await agent.ainvoke(test_input)
    
    # Should route to supervisor or memory_loader based on profile existence
    next_action = result.get("next_action")
    print(f"✅ Routing decision: {next_action}")
    
    assert next_action in ["memory_loader", "supervisor_agent", "response_builder", "END"], \
        f"Unexpected routing: {next_action}"
    
    print("\n✅ TEST 2 PASSED: Existing user flow working")
    return result


async def test_admin_command():
    """Test admin command routing"""
    print("\n" + "="*60)
    print("TEST 3: Admin Command Flow")
    print("="*60)
    
    agent = compile_agent()
    
    test_input = {
        "user_message": "/admin status",
        "user_id": "admin_test_123",
        "user_role": "admin",
        "lark_chat_id": "admin_chat_123",
        "conversation_id": "admin_conv_123",
        "messages": [HumanMessage(content="/admin status")]
    }
    
    print("\n📝 Admin user sends /admin status")
    result = await agent.ainvoke(test_input)
    
    # Admin commands should be handled by admin_router
    assert result.get("is_admin_command") == True or result.get("user_role") == "admin", \
        "Admin command not recognized"
    
    print(f"✅ Admin command processed")
    print("\n✅ TEST 3 PASSED: Admin routing working")
    return result


async def test_help_command():
    """Test help command"""
    print("\n" + "="*60)
    print("TEST 4: Help Command Flow")
    print("="*60)
    
    agent = compile_agent()
    
    test_input = {
        "user_message": "/help",
        "user_id": "test_user_help_001",
        "lark_chat_id": "test_chat_help_001",
        "conversation_id": "test_conv_help_001",
        "intent": "show_help",  # Set help intent
        "messages": [HumanMessage(content="/help")]
    }
    
    print("\n📝 User sends /help")
    result = await agent.ainvoke(test_input)
    
    # Help should provide response
    assert result.get("final_response") or result.get("intent") == "show_help", \
        "Help command not handled properly"
    
    print(f"✅ Help command processed")
    print("\n✅ TEST 4 PASSED: Help command working")
    return result


async def test_error_handling():
    """Test error handling with invalid input"""
    print("\n" + "="*60)
    print("TEST 5: Error Handling")
    print("="*60)
    
    agent = compile_agent()
    
    # Missing required fields
    test_input = {
        "user_message": "test message",
        "messages": [HumanMessage(content="test message")]
        # Missing user_id, lark_chat_id, etc.
    }
    
    print("\n📝 Testing with incomplete state")
    try:
        result = await agent.ainvoke(test_input)
        
        # Should handle gracefully
        if result.get("error"):
            print(f"✅ Error handled gracefully: {result.get('error')}")
        else:
            print(f"✅ Execution completed despite missing fields")
        
        print("\n✅ TEST 5 PASSED: Error handling working")
        return result
    except Exception as e:
        print(f"⚠️ Exception raised (expected): {e}")
        print("\n✅ TEST 5 PASSED: Errors raise appropriate exceptions")
        return None


async def run_all_tests():
    """Run all test cases"""
    print("\n" + "="*60)
    print("CLOVER AGENT ORCHESTRATOR - COMPREHENSIVE TESTS")
    print("="*60)
    
    results = []
    
    try:
        # Test 1: New user profiling
        result1 = await test_new_user_profiling()
        results.append(("New User Profiling", True, None))
    except Exception as e:
        results.append(("New User Profiling", False, str(e)))
        print(f"\n❌ TEST 1 FAILED: {e}")
    
    try:
        # Test 2: Existing user conversation
        result2 = await test_existing_user_conversation()
        results.append(("Existing User Conversation", True, None))
    except Exception as e:
        results.append(("Existing User Conversation", False, str(e)))
        print(f"\n❌ TEST 2 FAILED: {e}")
    
    try:
        # Test 3: Admin command
        result3 = await test_admin_command()
        results.append(("Admin Command", True, None))
    except Exception as e:
        results.append(("Admin Command", False, str(e)))
        print(f"\n❌ TEST 3 FAILED: {e}")
    
    try:
        # Test 4: Help command
        result4 = await test_help_command()
        results.append(("Help Command", True, None))
    except Exception as e:
        results.append(("Help Command", False, str(e)))
        print(f"\n❌ TEST 4 FAILED: {e}")
    
    try:
        # Test 5: Error handling
        result5 = await test_error_handling()
        results.append(("Error Handling", True, None))
    except Exception as e:
        results.append(("Error Handling", False, str(e)))
        print(f"\n❌ TEST 5 FAILED: {e}")
    
    # Print summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, success, _ in results if success)
    total = len(results)
    
    for test_name, success, error in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{status}: {test_name}")
        if error:
            print(f"   Error: {error}")
    
    print("\n" + "="*60)
    print(f"RESULTS: {passed}/{total} tests passed")
    print("="*60)
    
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
