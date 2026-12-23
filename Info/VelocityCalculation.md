Suppose that you have a 6-axis IMU sensor. Suppose you wanted to throw that sensor in the air and know its velocity at the moment of release. Given that the sensor provides only acceleration and gyroscopic data, this poses a significant challenge.

This document aims to provide a general solution for calculating instantaneous, vertical velocity of a given IMU sensor using only values known to the sensor.

To begin, the sensor reports acceleration and angular velocity in the x, y, and z axis, respectively<sup>1</sup>. These values can be interpreted as 3D vectors of the form,

$$
\vec{f}_{raw} = 
\begin{bmatrix} a_x \\ a_y \\ a_z \end{bmatrix} \qquad \vec{\omega}_{raw} = \begin{bmatrix} \omega_x \\ \omega_y \\ \omega_z \end{bmatrix}
$$

At first glance, the kinematic velocity integral appears fit for the task, and indeed it will be used to perform our final calculation, but it is not enough on it’s own. The formula in question is,

$$
\vec{v}(t) = \vec{v}_0 + \int_{t_0}^{t}\vec{a}(\tau)d\tau
$$

The general approach here is to find a known initial velocity, which at rest would be (0, 0, 0). Once this is known, we can begin programatically integrating acceleration multiplied by the sample period, with respect to time, for each sample. But before we get ahead of ourselves, we must first interpret acceleration in context. The acceleration reported by the IMU is interpreted from the specific force felt by the sensor. This raises a significant issue if we expect the sensor to rotate as centripetal force will skew the measurement. Thus our acceleration reading is a combination of gravitational acceleration, centripetal acceleration, and tangential acceleration. Before we can consider integrating our IMU readings, these additional vectors must be removed.

But of course, if we put garbage in, we will get garbage out so before we do anything at all, it’s important to insure that our sensor readings are calibrated. I took some time to gather data from the IMU at rest in 6 orientations (+x, -x, +y, -y, +z, -z) and after some analysis was able to find bias and scale values that I can use to normalize the acceleration vector. Using these scale and bias values, the general calibration form can be described,

$$
\vec{f}_{cal} = 
\begin{bmatrix} \frac{a_x - b_x}{s_x} \\ \frac{a_y - b_y}{s_y} \\ \frac{a_z - b_z}{s_z} \end{bmatrix}
$$

Now we can tackle the problem of spin. This calibrated value as previously described, includes centripetal and tangential acceleration, once those values are known we can subtract them from our calibrated acceleration vector to get a corrected acceleration vector that reports only gravitational, and linear acceleration,

$$
\vec{f}_{corr} = \vec{f}_{cal} - \vec{a}_c - \vec{a}_t
$$

These acceleration vectors are not known to the sensor and must be derived from our angular velocity as follows,

$$
\vec{a}_c = \vec{\omega}_k \times ( \vec{\omega}_k \times \vec{r} )
$$

$$
\vec{a}_t = \vec{\alpha} \times \vec{r}
$$

Centripetal acceleration can be derived from sensor measurements as well as physical placement of the sensor on the board. Tangential acceleration requires angular acceleration, which be derived as follows,

$$
\alpha = \frac{d\vec{\omega}_k}{d\tau}
$$

$$
d\vec{\omega} = 
\begin{bmatrix}
\Delta\omega_x \\
\Delta\omega_y \\
\Delta\omega_z
\end{bmatrix}
$$

$$
d\tau_k = t_k - t_{k-1}
$$

Now we can generalize our corrected acceleration vector as,

$$
\vec{f}_{corr} = \begin{bmatrix} \frac{a_x - b_x}{s_x} \\ \frac{a_y - b_y}{s_y} \\ \frac{a_z - b_z}{s_z} \end{bmatrix} - \vec{\omega}_k \times ( \vec{\omega}_k \times \vec{r} ) - (\frac{1}{t_k - t_{k-1}}) \begin{bmatrix} \Delta\omega_x \\ \Delta\omega_y \\ \Delta\omega_z \end{bmatrix}
$$

This calibrated and corrected acceleration vector is most of the solution we need here. The only thing left to correct for is orientation. To get to vertical velocity, we first need to transform this vector to be perpendicular to earth which of course requires tracking orientation. Let $\hat{u}$ be the unit vector describing “up” from the sensor’s point of view, at rest with the IMU face-up it must be (0, 0, 1). By continually updating $\hat{u}_k$ by rotating it by the incremental angular velocity measured by the gyro

$$
\hat{u}_k = \hat{u}_{k-1} - (\omega_k \times \hat{u}_{k-1})\Delta t
$$

Here it is important to note that our unit vector must be initialized, and can only do so when the board is facing “up”. To determine this we can look for an acceleration value from the accelerometer. At rest, with the board facing up, the z value from the accelerometer should read 9.8 m/s<sup>2</sup>. If we update at every time that state is reported we can re-initialize $\hat{u}$ before continuing to integrate, thereby resetting any drift.

This updated, current value of $\hat{u}$ should tell us how much to correct our acceleration vector and by dotting acceleration with $\hat{u}$, we can finally derive a vertical acceleration magnitude:

$$
a_k = (\vec{f}_{corr} \cdot \hat{u}_k) - g
$$

Expanding this to include each prior step yields a general formula for deriving instantaneous, vertical acceleration of the IMU sensor,

$$
a_k = \left({\begin{bmatrix} \frac{a_x - b_x}{s_x} \\ \frac{a_y - b_y}{s_y} \\ \frac{a_z - b_z}{s_z} \end{bmatrix} - [\vec{\omega}_k \times ( \vec{\omega}_k \times \vec{r} )] - \left[\left(\frac{1}{t_k - t_{k-1}}\begin{bmatrix} \Delta\omega_x \\ \Delta\omega_y \\ \Delta\omega_z \end{bmatrix}\right) \times \vec{r}\right] \cdot [\hat{u}_{k-1} - (\omega_k \times \hat{u}_{k-1})\Delta t]}\right) - g
$$

This is a monster, but should provide a relatively accurate approximation of instantaneous acceleration which we can plug into our original velocity equation which becomes,

$$
v_k = v_{k-1} + \left[\left({\begin{bmatrix} \frac{a_x - b_x}{s_x} \\ \frac{a_y - b_y}{s_y} \\ \frac{a_z - b_z}{s_z} \end{bmatrix} - [\vec{\omega}_k \times ( \vec{\omega}_k \times \vec{r} )] - \left[\left(\frac{1}{t_k - t_{k-1}}\begin{bmatrix} \Delta\omega_x \\ \Delta\omega_y \\ \Delta\omega_z \end{bmatrix}\right) \times \vec{r}\right]}\right) \cdot [\hat{u}_{k-1} - (\omega_k \times \hat{u}_{k-1})\Delta t] - g\right]\Delta t
$$

In this form, we can loop over this operation continuously along with our normalized acceleration magnitude to know when the IMU is in hand, $a_k = 0\frac{m}{s^2}$, and when the IMU is airborne, $a_k = -9.8\frac{m}{s^2}$. And we can know $v_k$, so long as we can find an initial known $v_0$ which can be assumed to be zero whenever we detect the the sensor to be at rest, $a_k \approx 0, ||\omega_k|| \approx 0$. By updating initial velocity values everytime the sensor is at rest drift can be accounted for in the long run.

Finally, the ultimate goal is to know velocity at the moment of release. Do do this we look for the edge condition from sensor in hand and sensor is airborne. When $a_k$ goes from $0\frac{m}{s^2} \rightarrow -9.8\frac{m}{s^2}$ the IMU can be assumed to have gone airborne within the last sample or so. In which case, the most recent value of $v_k$ can be assumed to be release velocity.

\*\*\* Notes

<sup>1</sup> Angular velocity has not been calibrated in these calculations. In testing, I found that gyro bias was less than $\approx -0.05 \frac{rad}{s}$ and is ignored for testing at this time. Once test data is collected and analyzed it may be necessary to account for this bias.
