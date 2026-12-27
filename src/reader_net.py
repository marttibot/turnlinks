"""The ink detection network of the 9 um readers, for the CPU, without other packages than PyTorch.
Part of TurnLinks, MIT licence.

It reads the public checkpoints of one family: ink_9um (Vesuvius Challenge team), Reader V3 and V4 (Domenico Russo), Argus V3
(ruiconte), all MIT. The network was designed by the team (ink-detection/koine_machines in ScrollPrize/villa, "3D stem, 2D
U-Net"); this is our own short version of it with the same layers. Input: 17 layers of CT values across a sheet, about 9 um
apart. Output: logit of ink for every pixel.
"""

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

WIDTHS, BLOCKS = (32, 64, 128, 256, 320, 320), (1, 3, 4, 6, 6, 6)
LAYERS = 17


class Conv(nn.Module):
    """Convolution, instance norm, and (if wanted) leaky ReLU."""

    def __init__(self, a, b, size=3, stride=1, bias=True, act=True):
        super().__init__()
        self.conv = nn.Conv2d(a, b, size, stride, size // 2, bias=bias)
        self.norm = nn.InstanceNorm2d(b, eps=1e-5, affine=True)
        self.act = act

    def forward(self, x):
        x = self.norm(self.conv(x))
        return F.leaky_relu(x, 0.01, inplace=True) if self.act else x


class Block(nn.Module):
    """Two convolutions with a way past them."""

    def __init__(self, a, b, stride):
        super().__init__()
        self.conv1, self.conv2, self.stride = Conv(a, b, stride=stride), Conv(b, b, act=False), stride
        self.skip = Conv(a, b, size=1, bias=False, act=False) if a != b else None

    def forward(self, x):
        past = F.avg_pool2d(x, self.stride, self.stride) if self.stride > 1 else x
        past = self.skip(past) if self.skip is not None else past
        return F.leaky_relu(self.conv2(self.conv1(x)) + past, 0.01)


class Reader(nn.Module):
    def __init__(self, channels=16):
        super().__init__()
        self.near = nn.ModuleList([nn.Conv3d(1, channels, 3, padding=1, bias=False), nn.InstanceNorm3d(channels, affine=True),
                                   nn.Conv3d(channels, channels, 3, padding=1, bias=False), nn.InstanceNorm3d(channels, affine=True)])  # fmt: skip
        self.depth = nn.Conv3d(channels, 1, 1)
        self.stem = Conv(2 * channels, WIDTHS[0])
        self.down = nn.ModuleList()
        before = WIDTHS[0]
        for i, (width, count) in enumerate(zip(WIDTHS, BLOCKS)):
            self.down.append(nn.Sequential(*(Block(before if j == 0 else width, width, 2 if i and j == 0 else 1) for j in range(count))))
            before = width
        self.up, self.join = nn.ModuleList(), nn.ModuleList()
        for i in range(len(WIDTHS) - 2, -1, -1):
            self.up.append(nn.ConvTranspose2d(WIDTHS[i + 1], WIDTHS[i], 2, 2))
            self.join.append(Conv(2 * WIDTHS[i], WIDTHS[i]))
        self.head = nn.Conv2d(WIDTHS[0], 1, 1)

    def forward(self, x):
        """x: (batch, layers, rows, columns), normalised."""
        x = x[:, None]
        x = F.leaky_relu(self.near[1](self.near[0](x)), 0.01, inplace=True)
        x = F.leaky_relu(self.near[3](self.near[2](x)), 0.01, inplace=True)
        weight = torch.softmax(self.depth(x).float(), 2).to(x.dtype)
        x = torch.cat([(x * weight).sum(2), x.amax(2)], 1)
        x = self.stem(x.contiguous(memory_format=torch.channels_last))
        kept = []
        for stage in self.down:
            x = stage(x)
            kept.append(x)
        for up, join, side in zip(self.up, self.join, kept[-2::-1]):
            x = join(torch.cat([up(x), side], 1))
        return self.head(x)[:, 0]


def rename(key):
    """Our name of a weight in the public checkpoints; None for the second names that they carry."""
    key = key.removeprefix("module.").removeprefix("network.")
    if "all_modules" in key:
        return None
    for a, b in (("depth_fusion.features.0.", "near.0."), ("depth_fusion.features.1.", "near.1."), ("depth_fusion.features.3.", "near.2."),
                 ("depth_fusion.features.4.", "near.3."), ("depth_fusion.attention_logits.", "depth."), ("shared_encoder.stem.convs.0.", "stem."),
                 ("shared_encoder.stages.", "down."), ("shared_decoder.transpconvs.", "up."), ("shared_decoder.stages.", "join."),
                 ("task_heads.ink.", "head."), (".blocks.", "."), (".skip.1.", ".skip."), (".convs.0.", ".")):  # fmt: skip
        key = key.replace(a, b)
    return key


def load(file):
    """The network with the weights of a checkpoint. Only numbers are read from the file, no code."""
    scalar = (getattr(np, "_core", None) or np.core).multiarray.scalar  # numpy 2 or 1
    with torch.serialization.safe_globals([scalar, np.dtype, np.dtypes.Float64DType]):
        state = torch.load(file, map_location="cpu", weights_only=True)
    state = state.get("ema_model") or state["model"]
    net = Reader()
    net.load_state_dict({rename(k): v for k, v in state.items() if rename(k)}, strict=True)
    for part in (net.stem, net.down, net.up, net.join, net.head):  # quicker on the CPU
        part.to(memory_format=torch.channels_last)
    return net.eval()


def normalise(tile):
    """As in training: values between the 1st and 99th percentile, minus the median, over 1.4826 x the median absolute
    deviation of the whole tile."""
    tile = tile.astype(np.float32)
    spread = tile.std()
    low, high = np.percentile(tile, [1, 99])
    np.clip(tile, low, high, out=tile)
    middle = np.median(tile)
    scale = 1.4826 * np.median(np.abs(tile - middle))
    if scale < 1e-6:
        scale = spread if spread >= 1e-6 else (high - low) / 2 if high - low >= 2e-6 else 1.0
    return (tile - middle) / scale
