from torch import nn
from torchvision.models import MobileNet_V2_Weights, mobilenet_v2


def create_model(num_classes: int, pretrained: bool = True):
    if num_classes < 2:
        raise ValueError("At least two plant classes are required")
    weights = MobileNet_V2_Weights.DEFAULT if pretrained else None
    model = mobilenet_v2(weights=weights)
    input_features = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(input_features, num_classes)
    return model
