from engine.mcp_controller import mcp_controller
import json

def test():
    # Start session
    print("Starting session...")
    res1 = mcp_controller.start_session(["topic_1_chap_1"], ["Photosynthesis"])
    print("Start result:", json.dumps(res1, indent=2))
    
    # Send user response
    print("\nSending response 1...")
    res2 = mcp_controller.process_input("I want to learn how plants eat.", res1["state"], ["topic_1_chap_1"], concept_graph={})
    print("Response 1:", json.dumps(res2, indent=2))
    
    # Send user response 2
    print("\nSending response 2...")
    res3 = mcp_controller.process_input("They use sunlight right?", res2["state"], ["topic_1_chap_1"], concept_graph={})
    print("Response 2:", json.dumps(res3, indent=2))

if __name__ == "__main__":
    test()
