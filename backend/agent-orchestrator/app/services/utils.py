import logging
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from io import BytesIO

# Setup logger
logger = logging.getLogger(__name__)

# Function to visualize a compiled langgraph workflow
def visualize_graph(graph_bytes: bytes):
    
    logger.info("Displaying compiled state graph visualization.")
    
    # Conver bytes to image
    img = mpimg.imread(BytesIO(graph_bytes))
    
    # Display image using matplotlib
    plt.figure(figsize=(12, 8))
    plt.title("Compiled LangGraph Workflow Visualization")
    plt.imshow(img)
    plt.axis('off')
    plt.show()