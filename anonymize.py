"""This module contains the anonymization."""
from typing import Union
import numpy as np
import torch
from torchvision import transforms

def load_model(model: str = 'deeplabv3_resnet50',
    pretrained: bool = True) -> torch.nn.Module:
    """Loads and returns a segmentation model from torchhub.
    Args:
    model(str): defines the model architecture. Options are:
    deeplabv3_resnet50, deeplabv3_resnet101 or
    deeplabv3_mobilenet_v3_large. Defaults to resnet_50
    pretrained(bool): use pretrained model. Defaults to True.
    Returns:
    torch.nn.Module: The model.
    """
    return torch.hub.load('pytorch/vision:v0.10.0',model,pretrained=pretrained)

class Anonymize:
    """Train and infer segmentation models for human anonymization."""
    def __init__(self,
    model: str = 'deeplabv3_resnet50',
    pretrained: bool = True):
        """
        Args:
        model(str): defines the model architecture. Options are:
        deeplabv3_resnet50, deeplabv3_resnet101 or
        deeplabv3_mobilenet_v3_large. Defaults to resnet_50
        pretrained(bool): use pretrained model. Defaults to True.
        """

        self.model = load_model(model, pretrained)
        self.preprocess = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]),
        ])
        self.human_class = 15

    def infer(self, images: Union[np.ndarray, torch.Tensor]) -> np.ndarray:
        """Predicts Human Instance Segmentation and return the anonymized
        images.
        Args:
        images (np.ndarray): the images/ video to process.
        Returns:
        np.ndarray: the anonymized images.
        """
        input_tensor = torch.stack([self.preprocess(image) for image in images])
        self.model.eval()
        with torch.no_grad():
            output = self.model(input_tensor)['out']
        output_predictions = output.argmax(1)
        mask = output_predictions == self.human_class
        images[mask] = (0, 0, 0)
        return images

    def infer_dummy(self, images: Union[np.ndarray, torch.Tensor]) -> np.ndarray:
        """Predicts Human Instance Segmentation and return the anonymized
        images.
        Args:
        images (np.ndarray): the images/ video to process.
        Returns:
        np.ndarray: the anonymized images.
        """
        # input_tensor = torch.stack([self.preprocess(image) for image in images])
        # self.model.eval()
        # with torch.no_grad():
        #     output = self.model(input_tensor)['out']
        # output_predictions = output.argmax(1)
        # mask = output_predictions == self.human_class
        # images[mask] = (0, 0, 0)
        return images